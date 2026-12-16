#include <boost/test/unit_test.hpp>
#include "data_manager/base_core_configuration.h"
#include <fstream>
#include <cstdio>
#include <stdexcept>
#include "polygon_receiver.h"

namespace
{
struct TestConfiguration : Base_Core_Configuration
{
    using Base_Core_Configuration::LoadCfgFile;
};
const char* path = "frequency-alignment-test.xml";
std::string config(const std::string& sources = "<bfreq freq='2000' db='75'/><bfreq freq='1000' db='80'/><bfreq freq='500' db='75'/>",
                   const std::string& material = "<bfreq freq='2000' absorb='.2' diffusion='.3' loi='0'/><bfreq freq='1000' absorb='.4' diffusion='.5' loi='2' affaiblissement='30'/>",
                   const std::string& fitting = "<bfreq freq='1000' alpha='.6' lambda='7' loi_diff='2'/>")
{
    return "<configuration workingdirectory='.'><condition_atmospherique humidite='50' pression='101325' temperature='20' z0='.1' alog='0' blin='0'/>"
        "<simulation pasdetemps='.005' duree_simulation='.2'><freq_enum>"
        "<bfreq freq='2000' docalc='0'/><bfreq freq='1000' docalc='1'/><bfreq freq='630' docalc='0'/><bfreq freq='500' docalc='0'/><bfreq freq='50' docalc='0'/>"
        "</freq_enum></simulation><sources><source id='1' name='Sparse' directivite='0' x='1' y='1' z='1' delay='0'>" + sources +
        "</source></sources><surface_absorption_enum><material id='1'>" + material +
        "</material></surface_absorption_enum><recepteursp><recepteur_ponctuel id='2' x='2' y='1' z='1' u='1' v='0' w='0' lbl='R'>"
        "<bfreq freq='1000' db='42'/><bfreq freq='500' db='12'/></recepteur_ponctuel></recepteursp>"
        "<encombrement_enum><encombrement id='3'>" + fitting + "</encombrement></encombrement_enum></configuration>";
}
void load(TestConfiguration& configuration, const std::string& text)
{
    { std::ofstream file(path); file << text; }
    CXml xml(path);
    configuration.LoadCfgFile(xml);
    std::remove(path);
}
}

BOOST_AUTO_TEST_CASE(sparse_frequency_tables_map_by_hz_and_keep_inactive_slots_safe)
{
    TestConfiguration configuration;
    load(configuration, config());
    BOOST_REQUIRE_EQUAL(configuration.freqList.size(), 5);
    BOOST_REQUIRE_EQUAL(configuration.freqList[3]->freqValue, 1000);
    BOOST_CHECK_EQUAL(configuration.srcList[0]->bandeFreqSource[3].db, 80);
    BOOST_CHECK_CLOSE(configuration.srcList[0]->bandeFreqSource[3].w_j, .0001f, .001);
    BOOST_CHECK_EQUAL(configuration.srcList[0]->bandeFreqSource[0].w_j, 0);
    BOOST_CHECK_CLOSE(configuration.materialList[0]->matSpectrumProperty[3].absorption, .4f, .001);
    BOOST_CHECK_CLOSE(configuration.materialList[0]->matSpectrumProperty[3].tau, .001f, .001);
    BOOST_CHECK_EQUAL(configuration.materialList[0]->matSpectrumProperty[3].reflectionLaw, REFLECTION_LAW_LAMBERT);
    BOOST_CHECK_EQUAL(configuration.recepteur_p_List[0]->bruit_spectre[3].db, 42);
    BOOST_CHECK_EQUAL(configuration.recepteur_p_List[0]->bruit_spectre[0].db, 0);
    BOOST_CHECK_CLOSE(configuration.encombrement_List[0]->encSpectrumProperty[3].alpha, .6f, .001);
    BOOST_CHECK_EQUAL(configuration.encombrement_List[0]->encSpectrumProperty[3].lambda, 7);
}

BOOST_AUTO_TEST_CASE(source_rows_outside_the_method_axis_do_not_shift_supported_bands)
{
    TestConfiguration configuration;
    load(configuration, config("<bfreq freq='25' db='90'/><bfreq freq='1000' db='80'/><bfreq freq='25000' db='70'/>"));
    BOOST_CHECK_EQUAL(configuration.srcList[0]->bandeFreqSource[3].db, 80);
    BOOST_CHECK_EQUAL(configuration.srcList[0]->bandeFreqSource[1].w_j, 0);
}

BOOST_AUTO_TEST_CASE(missing_active_source_material_or_fitting_band_is_rejected)
{
    TestConfiguration a, b, c;
    BOOST_CHECK_THROW(load(a, config("<bfreq freq='500' db='80'/>")), std::runtime_error);
    BOOST_CHECK_THROW(load(b, config("<bfreq freq='1000' db='80'/>", "<bfreq freq='500' absorb='.4'/>")), std::runtime_error);
    BOOST_CHECK_THROW(load(c, config("<bfreq freq='1000' db='80'/>", "<bfreq freq='1000' absorb='.4'/>", "<bfreq freq='500' alpha='.6'/>")), std::runtime_error);
    std::remove(path);
}

BOOST_AUTO_TEST_CASE(duplicate_source_frequency_is_rejected)
{
    TestConfiguration configuration;
    BOOST_CHECK_THROW(load(configuration, config("<bfreq freq='1000' db='80'/><bfreq freq='1000' db='75'/>")), std::runtime_error);
    std::remove(path);
}

BOOST_AUTO_TEST_CASE(polygon_sampling_once_only_triangle_edges_and_half_open_segments)
{
    PolygonReceiverTriangle a={{0,1,0},{0,0,1}},b={{1,1,0},{0,1,1}};
    PolygonReceiverCell cell;cell.area=1;cell.triangles.push_back(a);cell.triangles.push_back(b);
    BOOST_CHECK(cell.contains(.5,.5)); // common diagonal contributes once
    BOOST_CHECK(cell.contains(0,0));BOOST_CHECK(cell.contains(1,1));
    BOOST_CHECK(!cell.contains(1.1,.5));
    BOOST_CHECK(!PolygonSegmentCrossing(0));BOOST_CHECK(PolygonSegmentCrossing(1));
    BOOST_CHECK(!PolygonSegmentCrossing(-.001));BOOST_CHECK(!PolygonSegmentCrossing(1.001));
    for(int k=0;k<3;++k)std::swap(a.u[k],a.v[k]);
    BOOST_CHECK(a.contains(.2,.3));BOOST_CHECK(!a.contains(.8,.8));
    PolygonReceiverTriangle tiny={{0,1e-6,0},{0,0,1e-6}};
    BOOST_CHECK(tiny.contains(1e-7,1e-7));BOOST_CHECK(!tiny.contains(1e-4,1e-4));
}

BOOST_AUTO_TEST_CASE(polygon_sampling_independent_uniform_and_nonuniform_integrals)
{
    PolygonReceiverTriangle tri={{0,1,0},{0,0,1}};PolygonReceiverCell cell;cell.area=.5;cell.triangles.push_back(tri);
    const int n=2000;double uniform=0,nonuniform=0;
    for(int i=0;i<n;++i)for(int j=0;j<n;++j) {
        double x=(i+.5)/n,y=(j+.5)/n;
        if(cell.contains(x,y)){uniform+=1;nonuniform+=1+2*x;}
    }
    BOOST_CHECK_SMALL(uniform/(n*(double)n)/cell.area-1.,1e-3);
    // Independent analytic integral of 1+2x over x+y<=1 is 5/6.
    BOOST_CHECK_SMALL(nonuniform/(n*(double)n)/cell.area-5./3.,(5./3.)*1e-3);
    BOOST_CHECK_GT(std::abs(nonuniform/(n*(double)n)/cell.area-2.),.3);
}

BOOST_AUTO_TEST_CASE(polygon_sampling_configuration_rejects_bad_areas_and_coordinates)
{
    std::string cut="<recepteurss><recepteur_surfacique_coupe id='8' ax='0' ay='1' az='1' bx='0' by='0' bz='1' cx='1' cy='0' cz='1' resolution='1' estimator='spps-polygon-area-v1'><polygon_sampling version='1' grid_u='1' grid_v='1' area='.5'><cell row='0' col='0' area='.5'><triangle u0='0' v0='0' u1='1' v1='0' u2='0' v2='1'/></cell></polygon_sampling></recepteur_surfacique_coupe></recepteurss>";
    auto cfg=[&](std::string value){std::string text=config();text.insert(text.find("</configuration>"),value);return text;};
    TestConfiguration valid;load(valid,cfg(cut));BOOST_REQUIRE_EQUAL(valid.recepteur_scut_List.size(),1);
    BOOST_CHECK(valid.recepteur_scut_List[0]->polygonAware);BOOST_CHECK_CLOSE(valid.recepteur_scut_List[0]->polygonCells[0].area,.5,1e-6);
    TestConfiguration badArea,missingCoordinate;
    std::string bad=cut;bad.replace(bad.find("area='.5'"),9,"area='1'");BOOST_CHECK_THROW(load(badArea,cfg(bad)),std::runtime_error);
    bad=cut;bad.erase(bad.find("u1='1'"),6);BOOST_CHECK_THROW(load(missingCoordinate,cfg(bad)),std::runtime_error);
    std::remove(path);
}
