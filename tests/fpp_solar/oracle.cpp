// Development-only reference for FalconChristmas/fpp v10.5 SunRise.cpp.
#include "SunRise.h"
#include <cstdlib>
#include <iostream>
int main(int argc,char** argv) {
    if(argc!=5)return 2;
    SunRise sun;
    sun.calculate(std::atof(argv[1]),std::atof(argv[2]),(time_t)std::atoll(argv[3]),std::atoi(argv[4])?TT_CIVIL:TT_OFFICIAL);
    std::cout << "{\"hasRise\":" << (sun.hasRise?"true":"false") << ",\"hasSet\":" << (sun.hasSet?"true":"false")
              << ",\"rise\":" << sun.riseTime << ",\"set\":" << sun.setTime << "}";
}
