// Headless Vulkan replay of denoiser.generate(), excluding normalization.
// Input on a little-endian host: uint32 width, count, then float32 weights
// (a through f) and eight floats per pixel (seven features and masked noise).
#include <vulkan/vulkan.hpp>
#include <chrono>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <vector>

using Clock = std::chrono::steady_clock;
using Error = std::runtime_error;
constexpr auto compute = vk::ShaderStageFlagBits::eCompute;

struct Step {
    int32_t width, src, dst;
    float ct, st, cd, sd;
};
static_assert(sizeof(Step) == 28);

static std::pair<vk::PhysicalDevice, uint32_t> choose(vk::Instance instance) {
    const auto devices = instance.enumeratePhysicalDevices();
    for (bool preferDiscrete : {true, false}) {
        for (auto gpu : devices) {
            if (preferDiscrete && gpu.getProperties().deviceType != vk::PhysicalDeviceType::eDiscreteGpu)
                continue;
            const auto families = gpu.getQueueFamilyProperties();
            for (uint32_t i = 0; i < families.size(); ++i)
                if (families[i].queueFlags & vk::QueueFlagBits::eCompute) return {gpu, i};
        }
    }
    throw Error("no Vulkan compute queue");
}

static uint32_t memoryType(vk::PhysicalDevice gpu, uint32_t bits) {
    using Bit = vk::MemoryPropertyFlagBits;
    const auto host = Bit::eHostVisible | Bit::eHostCoherent;
    const auto props = gpu.getMemoryProperties();
    for (auto flags : {host | Bit::eDeviceLocal, host})
        for (uint32_t i = 0; i < props.memoryTypeCount; ++i)
            if ((bits & (1u << i)) && (props.memoryTypes[i].propertyFlags & flags) == flags) return i;
    throw Error("no coherent host-visible storage memory");
}

int main(int argc, char** argv) try {
    if (argc != 4) throw Error("usage: replay shader.spv inputs.bin outputs.bin");
    uint32_t width, count;
    std::ifstream input(argv[2], std::ios::binary | std::ios::ate);
    const auto length = input.tellg();
    input.seekg(0);
    input.read(reinterpret_cast<char*>(&width), 4);
    input.read(reinterpret_cast<char*>(&count), 4);
    if (!input || !(width & 1) || width > 65535 || !count || count > 65535)
        throw Error("expected odd width and positive count up to 65535");
    constexpr size_t weights = 2513;
    const uint64_t pixels = uint64_t(width)*width*count;
    const auto bytes = (weights+10*pixels)*sizeof(float);
    if (length != std::streamoff(8+(weights+8*pixels)*sizeof(float))) throw Error("wrong input length");
    std::ifstream shader(argv[1], std::ios::binary | std::ios::ate);
    const std::streamoff size = shader.tellg();
    if (size < 20 || size > 16*1024*1024 || size%4) throw Error("missing or invalid SPIR-V");
    std::vector<uint32_t> code(size/4);
    shader.seekg(0);
    if (!shader.read(reinterpret_cast<char*>(code.data()), size) || code[0] != 0x07230203)
        throw Error("invalid SPIR-V header");

    const auto start = Clock::now();
    auto instance = vk::createInstanceUnique({});
    const auto [gpu, family] = choose(*instance);
    const auto props = gpu.getProperties();
    if (bytes > props.limits.maxStorageBufferRange) throw Error("batch exceeds Vulkan storage limit");
    const float priority = 1;
    vk::DeviceQueueCreateInfo qinfo({}, family, 1, &priority);
    auto device = gpu.createDeviceUnique({{}, 1, &qinfo});
    auto queue = device->getQueue(family, 0);

    vk::UniqueDeviceMemory memory;
    auto buffer = device->createBufferUnique({{}, bytes, vk::BufferUsageFlagBits::eStorageBuffer});
    const auto req = device->getBufferMemoryRequirements(*buffer);
    memory = device->allocateMemoryUnique({req.size, memoryType(gpu, req.memoryTypeBits)});
    device->bindBufferMemory(*buffer, *memory, 0);
    auto* mapped = static_cast<float*>(device->mapMemory(*memory, 0, bytes));
    if (!input.read(reinterpret_cast<char*>(mapped), (weights+8*pixels)*sizeof(float)))
        throw Error("input read failed");

    constexpr auto storage = vk::DescriptorType::eStorageBuffer;
    vk::DescriptorSetLayoutBinding binding(0, storage, 1, compute);
    auto layout = device->createDescriptorSetLayoutUnique({{}, 1, &binding});
    vk::DescriptorPoolSize poolSize(storage, 1);
    auto pool = device->createDescriptorPoolUnique({{}, 1, 1, &poolSize});
    auto set = device->allocateDescriptorSets({*pool, 1, &*layout}).front();
    vk::DescriptorBufferInfo info(*buffer, 0, bytes);
    device->updateDescriptorSets(vk::WriteDescriptorSet(set, 0, 0, 1, storage, nullptr, &info), {});
    vk::PushConstantRange range(compute, 0, sizeof(Step));
    auto pipelineLayout = device->createPipelineLayoutUnique({{}, 1, &*layout, 1, &range});
    auto module = device->createShaderModuleUnique({{}, size_t(size), code.data()});
    vk::PipelineShaderStageCreateInfo stage({}, compute, *module, "main");
    auto pipeline = device->createComputePipelineUnique({}, {{}, stage, *pipelineLayout}).value;

    auto commands = device->createCommandPoolUnique({{}, family});
    auto cmd = device->allocateCommandBuffers({*commands, vk::CommandBufferLevel::ePrimary, 1}).front();
    cmd.begin({vk::CommandBufferUsageFlagBits::eOneTimeSubmit});
    constexpr auto bind = vk::PipelineBindPoint::eCompute;
    cmd.bindPipeline(bind, *pipeline);
    cmd.bindDescriptorSets(bind, *pipelineLayout, 0, set, {});
    constexpr double delta = 1.55/16;
    constexpr auto shaderStage = vk::PipelineStageFlagBits::eComputeShader;
    using Access = vk::AccessFlagBits;
    Step step{int32_t(width), -1, 0, 0, 0, float(std::cos(delta)), float(std::sin(delta))};
    for (int i = 0; i < 16; ++i) {
        step.ct = float(std::cos((16-i)*delta));
        step.st = float(std::sin((16-i)*delta));
        step.dst = int32_t((8+i%2)*pixels);
        cmd.pushConstants(*pipelineLayout, compute, 0, sizeof(step), &step);
        cmd.dispatch((width+7)/8, (width+7)/8, count);
        const bool last = i == 15;
        vk::MemoryBarrier barrier(Access::eShaderWrite, last ? Access::eHostRead : Access::eShaderRead);
        cmd.pipelineBarrier(shaderStage, last ? vk::PipelineStageFlagBits::eHost : shaderStage,
                            {}, barrier, {}, {});
        step.src = step.dst;
    }
    cmd.end();
    const auto ready = Clock::now();
    queue.submit(vk::SubmitInfo(0, nullptr, nullptr, 1, &cmd));
    queue.waitIdle();
    const auto done = Clock::now();
    std::ofstream output(argv[3], std::ios::binary);
    output.write(reinterpret_cast<char*>(mapped+weights+step.dst), pixels*sizeof(float));
    output.close();
    device->unmapMemory(*memory);
    if (!output) throw Error("output write failed");
    using Millis = std::chrono::duration<double, std::milli>;
    std::cout << "{\"device\":" << std::quoted(props.deviceName.data())
              << ",\"startup_ms\":" << Millis(ready-start).count()
              << ",\"batch_ms\":" << Millis(done-ready).count() << "}\n";
} catch (const std::exception& error) {
    std::cerr << "replay: " << error.what() << '\n';
    return 1;
}
