#ifndef ISIMPA_POLYGON_RECEIVER_H
#define ISIMPA_POLYGON_RECEIVER_H
#include <vector>
#include <cmath>
#include <limits>

// UV coordinates use the cut frame B + u*(C-B) + v*(A-B).
// A cell, including disconnected pieces, is one passive measurement.
struct PolygonReceiverTriangle {
    double u[3], v[3];
    bool contains(double x, double y) const {
        bool positive=false, negative=false;
        for(int i=0;i<3;++i) {
            int j=(i+1)%3;
            double a=(u[j]-u[i])*(y-v[i]),b=(v[j]-v[i])*(x-u[i]),d=a-b;
            // Scale roundoff to the actual edge products. An absolute epsilon
            // would turn a tiny retained sliver into a much larger detector.
            double tolerance=8*std::numeric_limits<double>::epsilon()*(std::abs(a)+std::abs(b));
            positive=positive || d>tolerance; negative=negative || d< -tolerance;
        }
        return !(positive && negative);
    }
    double areaUV() const { return std::abs((u[1]-u[0])*(v[2]-v[0])-(v[1]-v[0])*(u[2]-u[0]))*.5; }
};
struct PolygonReceiverCell {
    double area;
    std::vector<PolygonReceiverTriangle> triangles;
    PolygonReceiverCell():area(0){}
    bool contains(double u,double v) const {
        for(const auto& triangle:triangles)if(triangle.contains(u,v))return true;
        return false;
    }
};
inline bool PolygonSegmentCrossing(double t) { return t>0. && t<=1.; }
#endif
