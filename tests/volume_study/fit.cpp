// CPU replay of the Atmos v1 matched free-centre algorithm. Keep snapshots
// after each pass and check pass six against independent archived output.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <vector>

namespace {
using Row = std::array<float, 10>;
struct Contribution {
    int index;
    double weight;
};

// Enumerate the finite support used only during fitting. The transmission
// diagnostic uses *continuous*, normalized Gaussians with untruncated tails.
double support(const Row &row, const double *origin, const double *h, int n,
               std::vector<Contribution> &list) {
    double c[3];
    int first[3], last[3];
    for (int j = 0; j < 3; ++j) {
        c[j] = (row[j] - origin[j]) / h[j] - .5;
        constexpr int diagonal[] = {3, 6, 8};
        double r = 3.5 * std::sqrt(row[diagonal[j]] / (h[j] * h[j]));
        if (!std::isfinite(r) || !std::isfinite(c[j]))
            return 0;
        first[j] = int(std::ceil(std::clamp(c[j] - r, 0., double(n))));
        last[j] = int(std::floor(std::clamp(c[j] + r, -1., double(n - 1))));
    }
    double a = row[3] / (h[0] * h[0]), b = row[4] / h[0] / h[1], d = row[5] / h[0] / h[2],
           e = row[6] / (h[1] * h[1]), f = row[7] / h[1] / h[2], g = row[8] / (h[2] * h[2]);
    double xx = e * g - f * f, xy = d * f - b * g, xz = b * f - d * e, yy = a * g - d * d, yz = b * d - a * f,
           zz = a * e - b * b;
    double det = a * xx + b * xy + d * xz, sum = 0;
    if (!(det > 0))
        return 0;
    for (int k = first[2]; k <= last[2]; ++k)
        for (int j = first[1]; j <= last[1]; ++j)
            for (int i = first[0]; i <= last[0]; ++i) {
                double x = i - c[0], y = j - c[1], z = k - c[2];
                double q =
                    (xx * x * x + yy * y * y + zz * z * z + 2 * (xy * x * y + xz * x * z + yz * y * z)) / det;
                if (q > 12.25)
                    continue;
                double w = std::exp(-.5 * q);
                sum += w;
                list.push_back({i + n * (j + n * k), w});
            }
    return sum;
}
} // namespace

// history holds (passes+1) * budget rows including the random initialization.
extern "C" int fit(const float *field, int n, const double *origin, const double *h, double mass, int budget,
                   int passes, Row *history) {
    const int size = n * n * n;
    std::vector<double> ratio(size);
    // Cache supports within each pass to avoid a second rasterization.
    std::vector<Contribution> list;
    std::vector<std::size_t> offset(budget + 1);
    std::vector<double> gain(budget);
    std::vector<float> estimate(size);
    for (int p = 0; p < passes; ++p) {
        Row *rows = history + p * budget;
        list.clear();
        std::fill(estimate.begin(), estimate.end(), 0);
        for (int k = 0; k < budget; ++k) {
            double s = support(rows[k], origin, h, n, list);
            if (!(s > 0))
                return 2;
            gain[k] = rows[k][9] / (s * h[0] * h[1] * h[2]);
            offset[k + 1] = list.size();
            for (auto t = offset[k]; t < offset[k + 1]; ++t)
                estimate[list[t].index] += gain[k] * list[t].weight;
        }
        for (int i = 0; i < size; ++i)
            ratio[i] = estimate[i] ? double(field[i]) / estimate[i] : 0;
        double modeled = 0;
        for (int k = 0; k < budget; ++k) {
            double sum = 0, mean[3] = {}, moment[6] = {};
            for (auto t = offset[k]; t < offset[k + 1]; ++t) {
                auto [i, val] = list[t];
                double w = val * ratio[i];
                if (w == 0)
                    continue;
                sum += w;
                int pos[] = {i % n, i / n % n, i / n / n};
                int j = 0;
                for (int x = 0; x < 3; ++x) {
                    mean[x] += w * pos[x];
                    for (int y = x; y < 3; ++y)
                        moment[j++] += w * pos[x] * pos[y];
                }
            }
            if (!(sum > 0))
                return 3;
            Row &r = rows[k + budget];
            for (int x = 0; x < 3; ++x) {
                mean[x] /= sum;
                r[x] = origin[x] + (mean[x] + .5) * h[x];
            }
            int j = 0;
            for (int x = 0; x < 3; ++x)
                for (int y = x; y < 3; ++y) {
                    r[3 + j] = (moment[j] / sum - mean[x] * mean[y] + (x == y ? .035 : 0)) * h[x] * h[y];
                    ++j;
                }
            double m = sum * gain[k] * h[0] * h[1] * h[2];
            modeled += m;
            r[9] = m;
        }
        if (!(modeled > 0))
            return 4;
        for (int k = 0; k < budget; ++k)
            rows[k + budget][9] *= mass / modeled;
    }
    return 0;
}
