// Offline control for the two scalar-air scenes in the M7 review.
// Link no viewer or audio device. See docs/reference/milestone-7.md.
#include "air_tables.h"
#include "sonus/synth.h"
#include <cstdio>

namespace {
double rms(sonus::Synth& synth, float speed, float air) {
    constexpr int frames = sonus::Synth::rate;
    std::vector<float> stereo(2 * frames);
    synth.render(stereo.data(), frames, {0, 0, speed, air, 0});
    double sum = 0;
    for (double value : stereo) sum += value * value;
    return std::sqrt(sum / stereo.size());
}

bool sample(const char* body, double column, double radius) {
    AirTables tables(.000025, column, radius);
    bool valid = true;
    double previousLight = 0, previousWind = 1;
    for (double h : {0., 8000., 40000., AirTables::top}) {
        // Controlled input from the scalar branch of smooth.cpp. This
        // does not observe the live mixer or apply to explicit gas columns.
        const float air = h < AirTables::top ? float(column * std::exp(-h / 8000.)) : 0;
        const auto zenith = tables.sunlight(1., h);
        const double tangent = tables.sunlight(0., h)[1];
        sonus::Synth moving, still;
        const double wind = rms(moving, 90, air), rest = rms(still, 0, air);
        std::printf("%s,%.0f,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g\n", body, h, air,
                    zenith[0], zenith[1], zenith[2], tangent, wind, rest);
        valid &= rest == 0 && (air == 0 ? wind == 0 : wind > 0) && wind <= previousWind;
        for (double t : zenith) valid &= t >= 0 && t <= 1 && (column > 0 || t == 1);
        valid &= tangent >= 0 && tangent <= zenith[1] && zenith[1] >= previousLight;
        if (column > 0 && h == 0) valid &= tangent < zenith[1] && zenith[1] < 1;
        previousLight = zenith[1];
        previousWind = wind;
    }
    return valid;
}
}

int main() {
    std::puts("body,height_m,audio_air,T640,T550,T440,tangent550,rms90,rms0");
    const bool vacuum = sample("p5", 0, 2095517);
    const bool thin = sample("p12", .040333844, AirTables::legacyRadius);
    sonus::Synth exit;
    rms(exit, 90, .040333844f);
    const double tail = rms(exit, 90, 0);
    const double second = rms(exit, 90, 0);
    const double settled = rms(exit, 90, 0);
    std::fprintf(stderr, "p12 to vacuum RMS at 90 m/s, three successive seconds %.9g %.9g %.9g\n", tail, second, settled);
    return vacuum && thin && tail > second && second >= 0 && settled == 0 ? 0 : 1;
}
