/* ----------------------------------------------------------------------
* I-SIMPA (https://i-simpa.univ-gustave-eiffel.fr). This file is part of I-SIMPA.
*
* I-SIMPA is a GUI for 3D numerical sound propagation modelling dedicated
* to scientific acoustic simulations.
* Copyright (C) UMRAE, CEREMA, Univ Gustave Eiffel - Judicael Picaut, Nicolas Fortin
*
* I-SIMPA is free software; you can redistribute it and/or modify
* it under the terms of the GNU General Public License as published by
* the Free Software Foundation; either version 3 of the License, or
* (at your option) any later version.
* 
* I-SIMPA is distributed in the hope that it will be useful,
* but WITHOUT ANY WARRANTY; without even the implied warranty of
* MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
* GNU General Public License for more details.
* 
* You should have received a copy of the GNU General Public License
* along with this program; if not, write to the Free Software Foundation,
* Inc., 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301  USA or 
* see <http://ww.gnu.org/licenses/>
*
* For more information, please consult: <https://i-simpa.univ-gustave-eiffel.fr> or
* send an email to contact@noise-planet.org
*
* ----------------------------------------------------------------------*/

#include "data_calculation/calculsPropagation.h"
#include "base_core_configuration.h"
#include <iostream>
#include <string.h>
#include <map>
#include <memory>
#include <stdexcept>
#include <sstream>
#include <cstdlib>
#include "input_output/directivity/directivityParser.h"

using namespace CalculsGenerauxThermodynamique;
using namespace CGTconst;

namespace
{
double PolygonNumber(CXmlNode* node,const char* key) {
    CoreString text=node->GetProperty(key);char* end=NULL;
    double value=std::strtod(text.c_str(),&end);
    if(text.empty() || !end || *end || !std::isfinite(value))throw std::runtime_error(std::string("Invalid polygon sampling number: ")+key);
    return value;
}
// All native per-band arrays use the simulation frequency index. XML tables may
// be sparse, reordered, or contain extra bands; their row positions are not IDs.
std::vector<CXmlNode*> FrequencyRows(CXmlNode* owner,
                                    const std::vector<t_FreqUsage*>& frequencies,
                                    const char* kind, bool requireActive = true)
{
    std::map<int, CXmlNode*> byFrequency;
    for (std::vector<CXmlNode*>::iterator row = owner->GetFirstChild(); row != owner->GetLastChild(); ++row)
    {
        if ((*row)->GetName() != "bfreq") continue;
        const int hz = (*row)->GetProperty("freq").ToInt();
        if (hz <= 0 || !byFrequency.insert(std::make_pair(hz, *row)).second)
            throw std::runtime_error(std::string("Invalid or duplicate frequency in ") + kind);
    }
    std::vector<CXmlNode*> aligned(frequencies.size(), NULL);
    for (std::size_t index = 0; index < frequencies.size(); ++index)
    {
        std::map<int, CXmlNode*>::iterator row = byFrequency.find(frequencies[index]->freqValue);
        if (row != byFrequency.end()) aligned[index] = row->second;
        else if (requireActive && frequencies[index]->doCalculation)
        {
            std::ostringstream message;
            message << kind << " lacks selected frequency " << frequencies[index]->freqValue << " Hz";
            throw std::runtime_error(message.str());
        }
    }
    return aligned;
}
}

Base_Core_Configuration::Base_Core_Configuration( )
{
	tabIntProp = new entier[IPROP_LAST];
	tabFloatProp = new decimal[FPROP_LAST];
	memset(tabIntProp,0,sizeof(entier)*IPROP_LAST);
	memset(tabFloatProp,0,sizeof(decimal)*FPROP_LAST);
	tabStringProp = new CoreString[SPROP_LAST];
}

bool Base_Core_Configuration::LoadCfgFile( CXml& fichierXml, bool verbose_mode)
{
	bool force_abs_atmo=false;
	l_decimal abs_atmo=0;
	using namespace std;

	CXmlNode* root=fichierXml.GetRoot();
	if(root)
	{
		SetConfigInformation(SPROP_CORE_WORKING_DIRECTORY, root->GetProperty("workingdirectory"));
		if (verbose_mode) { cout << "Loading of the atmospheric condition.." << endl; }
		CXmlNode* atmoNode=root->GetChild("condition_atmospherique");
		if(atmoNode)
		{
			SetConfigInformation(FPROP_HUMIDITE,atmoNode->GetProperty("humidite").ToFloat());
			SetConfigInformation(FPROP_PRESSION_ATMOSPHERIQUE,atmoNode->GetProperty("pression").ToFloat());
			SetConfigInformation(FPROP_TEMPERATURE,atmoNode->GetProperty("temperature").ToFloat());
			//Calcul de la c�l�rite du son
			SetConfigInformation(FPROP_CELERITE,(float)CCalculsGenerauxThermodynamique::c_son(*FastGetConfigValue(FPROP_TEMPERATURE)+273.15));
			//Calcul de la masse volumique
			SetConfigInformation(FPROP_RHO,(float)CCalculsGenerauxThermodynamique::masse_vol(*FastGetConfigValue(FPROP_PRESSION_ATMOSPHERIQUE),*FastGetConfigValue(FPROP_TEMPERATURE)+273.15));
			SetConfigInformation(FPROP_Z0,atmoNode->GetProperty("z0").ToFloat());
			SetConfigInformation(FPROP_ALOG,atmoNode->GetProperty("alog").ToFloat());
			SetConfigInformation(FPROP_BLIN,atmoNode->GetProperty("blin").ToFloat());
			force_abs_atmo=(atmoNode->GetProperty("disable_absatmo_computation").ToInt()==1);
			abs_atmo=atmoNode->GetProperty("absatmo").ToFloat();
		}

		if (verbose_mode) { cout << "Loading of the simulation configuration.." << endl; }
		CXmlNode* simuNode=root->GetChild("simulation");
		if(simuNode)
		{
			SetConfigInformation(SPROP_RECEPTEUR_SURFACIQUE_FOLDER_PATH,simuNode->GetProperty("recepteurss_directory"));
			SetConfigInformation(SPROP_RECEPTEUR_SURFACIQUE_FILE_PATH,simuNode->GetProperty("recepteurss_filename"));

			if(simuNode->IsPropertyExist("recepteurss_cut_filename"))
				SetConfigInformation(SPROP_RECEPTEUR_SURFACIQUE_FILE_CUT_PATH,simuNode->GetProperty("recepteurss_cut_filename"));
			else
				SetConfigInformation(SPROP_RECEPTEUR_SURFACIQUE_FILE_CUT_PATH,"rs_cut.csbin");

			SetConfigInformation(SPROP_PONCTUAL_RECEIVER_FOLDER_PATH,simuNode->GetProperty("receiversp_directory"));
			SetConfigInformation(SPROP_PONCTUAL_RECEIVER_FILE_PATH,simuNode->GetProperty("receiversp_filename"));
			SetConfigInformation(SPROP_ADV_PONCTUAL_RECEIVER_FILE_PATH,simuNode->GetProperty("receiversp_filename_adv"));
			SetConfigInformation(SPROP_CUMUL_FILE_PATH,simuNode->GetProperty("cumul_filename"));
			SetConfigInformation(SPROP_MODEL_FILE_PATH,simuNode->GetProperty("modelName"));
			SetConfigInformation(SPROP_TETRAHEDRALIZATION_FILE_PATH,simuNode->GetProperty("tetrameshFileName"));
			SetConfigInformation(FPROP_TIME_STEP,simuNode->GetProperty("pasdetemps").ToFloat());
			SetConfigInformation(FPROP_SIMULATION_TIME,simuNode->GetProperty("duree_simulation").ToFloat());
			SetConfigInformation(IPROP_QUANT_TIMESTEP,(entier)(ceil((*FastGetConfigValue(FPROP_SIMULATION_TIME))/(*FastGetConfigValue(FPROP_TIME_STEP)))));

			SetConfigInformation(SPROP_DIRECTIVITY_FOLDER_PATH, simuNode->GetProperty("directivities_directory"));

			CXmlNode* frequNode=simuNode->GetChild("freq_enum");
			if(frequNode)
			{
				frequNode->OrderChildsByProperty("freq");
				std::vector<CXmlNode*>::iterator iterateurNoeuds;
				for (iterateurNoeuds = frequNode->GetFirstChild(); iterateurNoeuds != frequNode->GetLastChild(); iterateurNoeuds++)
				{
					t_FreqUsage* nvFreq=new t_FreqUsage;
					(*nvFreq).doCalculation=((*iterateurNoeuds)->GetProperty("docalc")=="1");
					if((*nvFreq).doCalculation)
						SetConfigInformation(IPROP_QUANT_BFREQ_TO_CALCULATE,(*FastGetConfigValue(IPROP_QUANT_BFREQ_TO_CALCULATE))+1);
                    (*nvFreq).freqValue=(*iterateurNoeuds)->GetProperty("freq").ToInt();
                    if (nvFreq->freqValue <= 0 || (!freqList.empty() && freqList.back()->freqValue >= nvFreq->freqValue))
                    {
                        delete nvFreq;
                        throw std::runtime_error("Invalid or duplicate simulation frequency");
                    }
					(*nvFreq).freqIndex=freqList.size();
					if(force_abs_atmo)
						(*nvFreq).absorption_atmospherique=abs_atmo;
					else
						(*nvFreq).absorption_atmospherique=CCalculsGenerauxThermodynamique::Coef_Att_Atmos((*nvFreq).freqValue,*FastGetConfigValue(FPROP_HUMIDITE),*FastGetConfigValue(FPROP_PRESSION_ATMOSPHERIQUE),*FastGetConfigValue(FPROP_TEMPERATURE)+273.15)*(logf(10.f)/10.f);
					(*nvFreq).densite_proba_absorption_atmospherique=expf(-(*nvFreq).absorption_atmospherique*(*FastGetConfigValue(FPROP_CELERITE)*(*FastGetConfigValue(FPROP_TIME_STEP))));
					freqList.push_back(nvFreq);
				}
			}
		}
		if (verbose_mode) { cout << "Loading of the emitter list.." << endl; }
		CXmlNode* srcNode=root->GetChild("sources");
		if(srcNode)
		{
			//Pour chaque source
			std::vector<CXmlNode*>::iterator iterateurNoeuds;

			for (iterateurNoeuds = srcNode->GetFirstChild(); iterateurNoeuds != srcNode->GetLastChild(); iterateurNoeuds++)
			{

				std::unique_ptr<t_Source> nvSourceOwner(new t_Source());
                t_Source* nvSource = nvSourceOwner.get();
				(*nvSource).Position.set((*iterateurNoeuds)->GetProperty("x").ToFloat(),(*iterateurNoeuds)->GetProperty("y").ToFloat(),(*iterateurNoeuds)->GetProperty("z").ToFloat());
				(*nvSource).type=(SOURCE_TYPE)(*iterateurNoeuds)->GetProperty("directivite").ToInt();
				(*nvSource).sourceDelay=(*iterateurNoeuds)->GetProperty("delay").ToFloat();
				nvSource->sourceName=(*iterateurNoeuds)->GetProperty("name");
				if((*nvSource).type==SOURCE_TYPE_UNIDIRECTION || (*nvSource).type == SOURCE_TYPE_DIRECTION)
				{
					vec3 uvwSrc((*iterateurNoeuds)->GetProperty("u").ToFloat(),(*iterateurNoeuds)->GetProperty("v").ToFloat(),(*iterateurNoeuds)->GetProperty("w").ToFloat());
					(*nvSource).Direction=(uvwSrc/uvwSrc.length());
				}
                const std::vector<CXmlNode*> sourceRows = FrequencyRows(*iterateurNoeuds, freqList, "Source");
                nvSource->bandeFreqSource = new t_Source_Freq[freqList.size()]();
                for (std::size_t index = 0; index < sourceRows.size(); ++index)
                {
                    if (!sourceRows[index]) continue; // inactive, unavailable band
                    nvSource->bandeFreqSource[index].db = sourceRows[index]->GetProperty("db").ToFloat();
                    nvSource->bandeFreqSource[index].w_j = _REF_W0_ * pow(10, nvSource->bandeFreqSource[index].db / 10);
                }
				nvSource->idsource=srcList.size();

				if ((*nvSource).type == SOURCE_TYPE_DIRECTION)
				{
					string directivityFile = (*iterateurNoeuds)->GetProperty("directivity_file");
					if (!directivityFile.empty())
					{
						if ( directivityList.find(directivityFile) == directivityList.end() )
						{
							string directivityFile_path = *FastGetConfigValue(SPROP_CORE_WORKING_DIRECTORY);
							directivityFile_path += *FastGetConfigValue(SPROP_DIRECTIVITY_FOLDER_PATH);
							directivityFile_path += directivityFile;

							t_DirectivityBalloon *directivity = new t_DirectivityBalloon();
							xhn_DirectivityParser fileparser;
							fileparser.parse(directivityFile_path, directivity);
							nvSource->directivity = directivity;
							directivityList[directivityFile] = nvSource->directivity;
							if (verbose_mode) { cout << "Directivity loaded : " << directivityFile_path << endl; }
						}
						else
						{
							nvSource->directivity = directivityList[directivityFile];
							if (verbose_mode) { cout << "Directivity linked to source : " << directivityFile << endl; }
						}
					}
				}

				srcList.push_back(nvSourceOwner.release());
			}
		}
		if (verbose_mode) { cout << srcList.size() << " emitters has been loaded." << endl; }
		CXmlNode* surfacesNode=root->GetChild("surface_absorption_enum");
		if (verbose_mode) { cout << "Loading of the materials.." << endl; }
		if(surfacesNode)
		{
			//Pour chaque mat�riaux
			std::vector<CXmlNode*>::iterator iterateurNoeuds;

			for (iterateurNoeuds = surfacesNode->GetFirstChild(); iterateurNoeuds != surfacesNode->GetLastChild(); iterateurNoeuds++)
			{

				std::unique_ptr<t_Material> nvMaterialOwner(new t_Material());
                t_Material* nvMaterial = nvMaterialOwner.get();
				nvMaterial->outsideMaterialIndice=(*iterateurNoeuds)->GetProperty("id").ToInt();
				if((*iterateurNoeuds)->IsPropertyExist("side_material"))
				{
					nvMaterial->doubleSidedMaterialEffect=((*iterateurNoeuds)->GetProperty("side_material").ToInt()==1);
				}
                const std::vector<CXmlNode*> materialRows = FrequencyRows(*iterateurNoeuds, freqList, "Material");
                nvMaterial->matSpectrumProperty = new t_Material_BFreq[freqList.size()]();
                for (std::size_t index = 0; index < materialRows.size(); ++index)
                {
                    CXmlNode* row = materialRows[index];
                    if (!row) continue;
                    t_Material_BFreq& band = nvMaterial->matSpectrumProperty[index];
                    band.absorption = row->GetProperty("absorb").ToFloat();
                    band.diffusion = row->GetProperty("diffusion").ToFloat();
                    band.dotransmission = row->IsPropertyExist("affaiblissement");
                    if (band.dotransmission)
                    {
                        band.affaiblissement = row->GetProperty("affaiblissement").ToFloat();
                        band.tau = pow(10, -band.affaiblissement / 10.);
                    }
                    band.reflectionLaw = (REFLECTION_LAW)row->GetProperty("loi").ToInt();
                }
				materialList.push_back(nvMaterialOwner.release());
			}
		}
		if (verbose_mode) { cout << materialList.size() << " materials has been loaded." << endl; }
		CXmlNode* recepteurspNode=root->GetChild("recepteursp");
		if (verbose_mode) { cout << "Loading of the punctual receivers" << endl; }
		if(recepteurspNode)
		{
			//Pour chaque r�cepteur ponctuel
			// Initialisation des valeurs
			std::vector<CXmlNode*>::iterator iterateurNoeuds;
			const entier nbpasdetemps=*FastGetConfigValue(IPROP_QUANT_TIMESTEP);
			for (iterateurNoeuds = recepteurspNode->GetFirstChild(); iterateurNoeuds != recepteurspNode->GetLastChild(); iterateurNoeuds++)
			{
				std::unique_ptr<t_Recepteur_P> nvRecepteurpOwner(new t_Recepteur_P(freqList.size(),nbpasdetemps));
                t_Recepteur_P* nvRecepteurp = nvRecepteurpOwner.get();
				//Initialisation du tableau des pas de temps en fonction des bandes de fr�quences utilis�es
				for(uentier idfreq=0;idfreq<freqList.size();idfreq++)
					if(freqList[idfreq]->doCalculation)
						nvRecepteurp->InitFreq(idfreq);
				(*nvRecepteurp).position.set((*iterateurNoeuds)->GetProperty("x").ToFloat(),(*iterateurNoeuds)->GetProperty("y").ToFloat(),(*iterateurNoeuds)->GetProperty("z").ToFloat());
				(*nvRecepteurp).index=(*iterateurNoeuds)->GetProperty("id").ToInt();
				(*nvRecepteurp).lblRp=(*iterateurNoeuds)->GetProperty("lbl");
				(*nvRecepteurp).idrp=recepteur_p_List.size();
				vec3 uvwRecp((*iterateurNoeuds)->GetProperty("u").ToFloat(),(*iterateurNoeuds)->GetProperty("v").ToFloat(),(*iterateurNoeuds)->GetProperty("w").ToFloat());
				(*nvRecepteurp).orientation=(uvwRecp/uvwRecp.length());
                // Background noise is optional in configurations from external cores.
                const std::vector<CXmlNode*> noiseRows = FrequencyRows(*iterateurNoeuds, freqList, "Receiver noise", false);
                for (std::size_t index = 0; index < noiseRows.size(); ++index)
                    nvRecepteurp->bruit_spectre[index].db = noiseRows[index] ? noiseRows[index]->GetProperty("db").ToFloat() : 0;
				recepteur_p_List.push_back(nvRecepteurpOwner.release());
			}
		}
		CXmlNode* recepteurssNode=root->GetChild("recepteurss");
		if (verbose_mode) { cout << "Loading of the surfaces receivers" << endl; }
		if(recepteurssNode)
		{
			//Pour chaque r�cepteur surfacique
			// Initialisation des valeurs
			std::vector<CXmlNode*>::iterator iterateurNoeuds;
			for (iterateurNoeuds = recepteurssNode->GetFirstChild(); iterateurNoeuds != recepteurssNode->GetLastChild(); iterateurNoeuds++)
			{
				if((*iterateurNoeuds)->GetName()=="recepteur_surfacique")
				{
					r_Surf *nvRecepteurs=new r_Surf();
					(*nvRecepteurs).idRecepteurS=(*iterateurNoeuds)->GetProperty("id").ToInt();
					(*nvRecepteurs).name=(*iterateurNoeuds)->GetProperty("name");
					recepteur_s_List.push_back(nvRecepteurs);
				}else if((*iterateurNoeuds)->GetName()=="recepteur_surfacique_coupe")
				{
					this->SetConfigInformation(IPROP_CUTTING_PLANE_USAGE,true);
					r_SurfCut* nvRecepteurs=new r_SurfCut();
					(*nvRecepteurs).name=(*iterateurNoeuds)->GetProperty("name");
					(*nvRecepteurs).idRecepteurS=(*iterateurNoeuds)->GetProperty("id").ToInt();
					(*nvRecepteurs).Avert.set((*iterateurNoeuds)->GetProperty("ax").ToFloat(),(*iterateurNoeuds)->GetProperty("ay").ToFloat(),(*iterateurNoeuds)->GetProperty("az").ToFloat());
					(*nvRecepteurs).Bvert.set((*iterateurNoeuds)->GetProperty("bx").ToFloat(),(*iterateurNoeuds)->GetProperty("by").ToFloat(),(*iterateurNoeuds)->GetProperty("bz").ToFloat());
					(*nvRecepteurs).Cvert.set((*iterateurNoeuds)->GetProperty("cx").ToFloat(),(*iterateurNoeuds)->GetProperty("cy").ToFloat(),(*iterateurNoeuds)->GetProperty("cz").ToFloat());
					(*nvRecepteurs).planeNormal=FaceNormal((*nvRecepteurs).Avert,(*nvRecepteurs).Bvert,(*nvRecepteurs).Cvert);
					decimal resolution=(*iterateurNoeuds)->GetProperty("resolution").ToFloat();
					if(!std::isfinite(resolution) || resolution<=0)throw std::runtime_error("Surface receiver resolution must be finite and positive");
					vec3 BC=(*nvRecepteurs).Cvert-(*nvRecepteurs).Bvert;
					vec3 BA=(*nvRecepteurs).Avert-(*nvRecepteurs).Bvert;
					uentier NbCellU=(uentier)ceilf(BC.length()/resolution);
					uentier NbCellV=(uentier)ceilf(BA.length()/resolution);
					float Ucell_size=BC.length()/NbCellU;
					float Vcell_size=BA.length()/NbCellV;
					(*nvRecepteurs).NbCellU=NbCellU;
					(*nvRecepteurs).NbCellV=NbCellV;
					(*nvRecepteurs).UCellSize=Ucell_size;
					(*nvRecepteurs).VCellSize=Vcell_size;
					CoreString estimator=(*iterateurNoeuds)->GetProperty("estimator");
					if(!estimator.empty() && estimator!="legacy-cover-grid-clipped-v2" && estimator!="spps-polygon-area-v1")
						throw std::runtime_error("Unsupported surface receiver estimator");
					CXmlNode* sampling=(*iterateurNoeuds)->GetChild("polygon_sampling");
					if(estimator=="spps-polygon-area-v1") {
						if(!sampling || sampling->GetProperty("version")!="1")throw std::runtime_error("Missing polygon sampling v1 definition");
						int nu=sampling->GetProperty("grid_u").ToInt(),nv=sampling->GetProperty("grid_v").ToInt();
						if(nu<=0 || nv<=0 || (double)nu*nv>100000)throw std::runtime_error("Invalid polygon sampling grid");
						nvRecepteurs->NbCellU=nu;nvRecepteurs->NbCellV=nv;nvRecepteurs->UCellSize=BC.length()/nu;nvRecepteurs->VCellSize=BA.length()/nv;
						nvRecepteurs->polygonAware=true;nvRecepteurs->polygonCells.resize(nu*nv);
						vec3 areaNormal;areaNormal.cross(BC,BA);
						double scale=(double)areaNormal.length(),total=0;size_t triangles=0;
						for(auto cell=sampling->GetFirstChild();cell!=sampling->GetLastChild();++cell) {
							if((*cell)->GetName()!="cell")throw std::runtime_error("Unknown polygon sampling entry");
							int row=(*cell)->GetProperty("row").ToInt(),col=(*cell)->GetProperty("col").ToInt();
							if(row<0 || row>=nu || col<0 || col>=nv)throw std::runtime_error("Invalid polygon cell index");
							auto& target=nvRecepteurs->polygonCells[row*nv+col];
							if(!target.triangles.empty())throw std::runtime_error("Duplicate polygon measurement cell");
							target.area=PolygonNumber(*cell,"area");double area=0;
							for(auto piece=(*cell)->GetFirstChild();piece!=(*cell)->GetLastChild();++piece) {
								if((*piece)->GetName()!="triangle" || ++triangles>100000)throw std::runtime_error("Invalid polygon triangle list");
								PolygonReceiverTriangle tri;
								for(int k=0;k<3;++k) {
									tri.u[k]=PolygonNumber(*piece,(std::string("u")+char('0'+k)).c_str());
									tri.v[k]=PolygonNumber(*piece,(std::string("v")+char('0'+k)).c_str());
									if(!std::isfinite(tri.u[k]) || !std::isfinite(tri.v[k]) || tri.u[k]<(double)row/nu-1e-8 || tri.u[k]>(double)(row+1)/nu+1e-8 || tri.v[k]<(double)col/nv-1e-8 || tri.v[k]>(double)(col+1)/nv+1e-8)throw std::runtime_error("Polygon triangle lies outside its measurement cell");
								}
								if(tri.areaUV()<=0)throw std::runtime_error("Degenerate polygon measurement triangle");
								area+=tri.areaUV()*scale;target.triangles.push_back(tri);
							}
							if(target.triangles.empty() || !std::isfinite(target.area) || target.area<=0 || std::abs(area-target.area)>std::max(1e-8,target.area*2e-5))throw std::runtime_error("Polygon measurement area mismatch");
							total+=target.area;
						}
						double expected=PolygonNumber(sampling,"area");
						if(total<=0 || !std::isfinite(expected) || std::abs(total-expected)>std::max(1e-8,total*1e-8))throw std::runtime_error("Polygon domain area mismatch");
					} else if(sampling)throw std::runtime_error("Polygon definition requires its declared estimator");
					recepteur_scut_List.push_back(nvRecepteurs);
				}
			}
		}
		CXmlNode* encombrementNode=root->GetChild("encombrement_enum");
		if (verbose_mode) { cout << "Loading of the obstructions" << endl; }
		if(encombrementNode)
		{
			//Pour chaque encombrement
			// Initialisation des valeurs
			std::vector<CXmlNode*>::iterator iterateurNoeuds;
			for (iterateurNoeuds = encombrementNode->GetFirstChild(); iterateurNoeuds != encombrementNode->GetLastChild(); iterateurNoeuds++)
			{
				std::unique_ptr<t_Encombrement> nvEncombrementOwner(new t_Encombrement(freqList.size()));
                t_Encombrement* nvEncombrement = nvEncombrementOwner.get();
				(*nvEncombrement).idEncombrement=(*iterateurNoeuds)->GetProperty("id").ToInt();
                const std::vector<CXmlNode*> fittingRows = FrequencyRows(*iterateurNoeuds, freqList, "Fitting");
                for (std::size_t index = 0; index < fittingRows.size(); ++index)
                {
                    nvEncombrement->encSpectrumProperty[index] = t_Encombrement_BFreq();
                    CXmlNode* row = fittingRows[index];
                    if (!row) continue;
                    nvEncombrement->encSpectrumProperty[index].alpha = row->GetProperty("alpha").ToFloat();
                    nvEncombrement->encSpectrumProperty[index].lambda = row->GetProperty("lambda").ToFloat();
                    nvEncombrement->encSpectrumProperty[index].law_diffusion = (DIFFUSION_LAW)row->GetProperty("loi_diff").ToInt();
                }

				encombrement_List.push_back(nvEncombrementOwner.release());
			}
		}
	}
	return true;
}

Base_Core_Configuration::~Base_Core_Configuration( )
{
	delete[] tabFloatProp;
	delete[] tabIntProp;
	delete[] tabStringProp;

	for(uentier i=0;i<materialList.size();i++)
		delete materialList[i];
	for(uentier i=0;i<srcList.size();i++)
		delete srcList[i];
	for(uentier i=0;i<freqList.size();i++)
		delete freqList[i];
	for (std::map<std::string, t_DirectivityBalloon*>::iterator it = directivityList.begin(); it != directivityList.end(); ++it)
		delete it->second;
	for(uentier i=0;i<recepteur_p_List.size();i++)
		delete recepteur_p_List[i];
	for(uentier i=0;i<recepteur_s_List.size();i++)
		delete recepteur_s_List[i];
	for(uentier i=0;i<recepteur_scut_List.size();i++)
		delete recepteur_scut_List[i];
	for(uentier i=0;i<encombrement_List.size();i++)
		delete encombrement_List[i];
}


void Base_Core_Configuration::SetConfigInformation(BASE_FPROP propertyIndex,decimal valeur)
{
	tabFloatProp[propertyIndex]=valeur;
}
void Base_Core_Configuration::SetConfigInformation(BASE_SPROP propertyIndex,CoreString valeur)
{
	tabStringProp[propertyIndex]=valeur;
}
void Base_Core_Configuration::SetConfigInformation(BASE_IPROP propertyIndex,entier valeur)
{
	tabIntProp[propertyIndex]=valeur;
}


t_Material* Base_Core_Configuration::GetMaterialByOutsideIndex( uentier outsideIndex )
{
	uentier sizeOfMaterials=materialList.size();
	for(uentier i=0;i<sizeOfMaterials;i++)
		if((*materialList[i]).outsideMaterialIndice==outsideIndex)
			return materialList[i];
	return NULL;
}


t_Encombrement* Base_Core_Configuration::GetEncombrementByOutsideIndex( uentier outsideIndex )
{
	uentier sizeOfEncombrements=encombrement_List.size();
	for(uentier i=0;i<sizeOfEncombrements;i++)
		if((*encombrement_List[i]).idEncombrement==(entier)outsideIndex)
			return encombrement_List[i];
	return NULL;
}
