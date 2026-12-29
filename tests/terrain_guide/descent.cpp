// Record only locations actually requested by the bounded Bodies reader.
// The full height field here acts as a replayable oracle for withheld sites.
#include "modules/drainage/descent.h"
#include <iostream>
#include <vector>

int main() {
    int start, budget;
    while (std::cin >> start >> budget) {
        std::vector<double> height(31*31);
        for (auto& h : height)
            if (!(std::cin >> h)) return 1;
        std::vector<int> reads;
        auto result = drainage::descent(31, start, 0., budget, [&](int i) {
            reads.push_back(i);
            return height.at(i);
        });
        if (result.samples != int(reads.size())) return 2;
        std::cout << result.certified << ' ' << result.samples;
        for (int i : reads) std::cout << ' ' << i;
        for (int i : result.path) std::cout << ' ' << i;
        std::cout << '\n';
    }
}
