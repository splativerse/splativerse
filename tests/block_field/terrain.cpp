// Sample full L0 pages identified by face, x, z using the normal plate terrain.
#include "land/planet.h"
#include <iostream>
#include <iomanip>
#include <cmath>
using namespace parametric;
int main(int argc, char** argv) {
    if (argc!=2) return 1;
    PlanetSpec spec; spec.seed=1; spec.landforms="plates"; spec.sea=std::stod(argv[1]);
    const auto planet=planetOf(spec);
    std::cout<<std::setprecision(17);
    Planet::Tile t;
    while (std::cin>>t.face>>t.x>>t.z) {
        const auto ground=planet.ground(t,true);
        const auto samples=ground.surfaceSamples();
        const auto sea=planet.seaLevel();
        for (int i=0;i<64;++i) {
            const int x=4+8*(i%8), z=4+8*(i/8), k=z*65+x;
            const auto& p=ground.point[k];
            const double a=ground.origin[0]+p[0], b=ground.origin[1]+p[1], c=ground.origin[2]+p[2];
            const double r=std::hypot(a,b,c);
            int wet=0;
            for (int off : {0,-4,4,-4*65,4*65}) wet += ground.height[k+off] <= sea;
            std::cout<<a/r<<" "<<b/r<<" "<<c/r<<" "<<samples[i].height<<" "<<sea<<" "<<samples[i].grade<<" "<<wet/5.;
            for (int off : {-4,4,-4*65,4*65}) std::cout<<" "<<ground.height[k+off];
            // Intermediate elevations, centre outwards for each edge in reliefM order.
            for (int stride : {-1,1,-65,65})
                for (int step=1;step<4;++step) std::cout<<" "<<ground.height[k+step*stride];
            std::cout<<"\n";
        }
    }
}
