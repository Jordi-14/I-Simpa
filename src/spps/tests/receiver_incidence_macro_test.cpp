#include <boost/test/unit_test.hpp>
#include <algorithm>
#include <cmath>
#include <Core/mathlib.h>

// Boost.Test and Windows headers can expose these macros even when the core
// itself does not include windows.h. The public helper must compile unchanged.
#ifdef min
#undef min
#endif
#ifdef max
#undef max
#endif
#define min(a,b) ((a)<(b)?(a):(b))
#define max(a,b) ((a)>(b)?(a):(b))
#include "../input_output/receiver_incidence.h"
#undef min
#undef max

BOOST_AUTO_TEST_CASE(receiver_incidence_tolerates_windows_minmax_macros)
{
    BOOST_CHECK_CLOSE(ReceiverIncidenceCosine(vec3(0,0,1),vec3(0,0,343)),1.f,.0001);
    BOOST_CHECK(ReceiverIncidenceCosine(vec3(0,0,1),vec3(1,0,0))>0);
}
