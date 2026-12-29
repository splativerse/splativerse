// Reuse Bodies' flood and receiver implementation on each candidate.
#include "modules/drainage/drainage.h"
#include <iostream>
int main() {
  std::vector<double> h(31 * 31);
  while (std::cin >> h[0]) {
    for (int i = 1; i < 961; ++i)
      if (!(std::cin >> h[i]))
        return 1;
    auto route = drainage::analyze(31, 64, h, 0);
    for (auto &c : route.cells)
      std::cout << c.receiver << ' ';
    std::cout << '\n';
  }
}
