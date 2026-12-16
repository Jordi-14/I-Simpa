#pragma once
#include <algorithm>
#include <cmath>
#include <Core/mathlib.h>

// Surface SPL requires 1 / |cos(theta)|. Computing acos() followed by cos()
// can produce NaN when float rounding puts a nearly parallel dot ratio above 1.
inline decimal ReceiverIncidenceCosine(const vec3& normal, const vec3& direction)
{
    const decimal denominator = normal.length() * direction.length();
    const decimal value = denominator > 0 ? std::fabs(normal.dot(direction) / denominator) : 0;
    return (std::max)((decimal)1e-9, (std::min)((decimal)1, value));
}
