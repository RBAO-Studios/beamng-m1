"""Copies of BeamNG's material definitions for the plants used; the textures stay in the game's shared folder."""
import json
A='/assets/materials/';E='tree/eucalyptus/';C='foliage/bush/t_creosote/'
F=dict(alphaTest=True,doubleSided=True,invertBackFaceNormals=True,subSurface=True,translucentZWrite=True)
def st(b,ao=1,n=None,o=None,r=None,col=None,op=1,**k):         # b: folder/name without the ending; n, o, r where they differ
    s=dict(baseColorMap=A+(col or b)+'_b.color.png',normalMap=A+(n or b+'_nm')+'.normal.png',roughnessMap=A+(r or b)+'_r.data.png')
    if ao:s['ambientOcclusionMap']=A+b+'_ao.data.png'
    if op:s['opacityMap']=A+(o or b+'_o')+'.data.png'
    s.update(k);return s
def m(n,stage,**k):d={'name':n,'mapTo':n,'class':'Material','Stages':[stage,{},{},{}] if stage else []};d.update(k);d['version']=1.5;return n,d
T='tree/tropical/tro_tree_1_trunk/';sc='tree/scraggly/'
M=dict([
 m('m_eucalyptus_bark',st(E+'m_eucalyptus_bark/t_eucalyptus_bark',op=0,detailBaseColorMapStrength=3,detailMap=A+T+'t_tropical_bark_variation_1_detail.data.png',detailNormalMapStrength=.25,detailScale=[.25,1])),
 m('m_eucalyptus_bark_02',st(E+'m_eucalyptus_bark_02/t_eucalyptus_bark_02',ao=0,normalMapStrength=2,detailBaseColorMapStrength=2,detailNormalMap=A+T+'t_tro_bark_01_detail_nm.normal.png',detailScale=[1,4]),alphaRef=147,alphaTest=True,translucentZWrite=True),
 m('m_eucalyptus_branches',st(E+'m_eucalyptus_branches/t_eucalyptus_branches',baseColorFactor=[.915611982,.896906018,.872148991,1]),alphaRef=90,subSurfaceIntensity=.01,**F),
 m('m_eucalyptus_foliage',st(E+'m_eucalyptus_foliage/t_eucalyptus_foliage'),alphaRef=110,**F),
 m('m_eucalyptus_merged_foliage',st(E+'m_eucalyptus_merged_foliage/t_eucalyptus_merged_foliage'),alphaRef=80,subSurfaceIntensity=.206,**F),
 m('m_creosote_dead_branches',st(C+'t_creosote_dead_branches/t_creosote_dead_branches',normalMapStrength=2,baseColorFactor=[.727931976,.673483014,.648163021,1]),alphaRef=90,subSurfaceIntensity=.01,**F),
 m('m_creosote_foliage_green_dry',st(C+'t_creosote_foliage_dry/t_creosote_foliage_dry',col=C+'t_creosote_foliage_green_dry/t_creosote_foliage_green_dry',n=C+'t_creosote_foliage_dry/t_creosote_foliage_green_nm',o=C+'t_creosote_foliage_dry/t_creosote_foliage_green_o'),alphaRef=80,subSurfaceIntensity=1,**F),
 m('m_creosote_foliage_green_dry_02',st(C+'t_creosote_foliage_dry_02/t_creosote_foliage_dry_02',col=C+'t_creosote_foliage_green_dry_02/t_creosote_foliage_green_dry_02',n=C+'t_creosote_foliage_dry_02/t_creosote_foliage_green_02_nm',o=C+'t_creosote_foliage_dry_02/t_creosote_foliage_green_02_o',opacityFactor=.908),alphaRef=80,subSurfaceIntensity=1,**F),
 m('scraggly',st(sc+'t_scraggly/t_scraggly',normalMapStrength=2),alphaRef=110,subSurfaceIntensity=1,annotation='NATURE',**F),
 m('scraggly_branches',st(sc+'t_scraggly_branches/t_scraggly_branches',detailNormalMap=A+'tree/cork_oak/t_cork_oak_trunk/t_cork_oak_trunk_nm.normal.png',detailScale=[2,4]),alphaRef=70,subSurfaceIntensity=.01,annotation='NATURE',**F),
 m('m_scraggly_distant',st(sc+'t_scraggly_distant/t_scraggly_distant'),alphaRef=80,subSurfaceIntensity=1,dynamicCubemap=True,**F),
 m('fluffy',st('foliage/bush/t_fluffy/t_fluffy'),alphaRef=84,subSurfaceIntensity=1,annotation='NATURE',**F),
 m('leaves_thin',None,groundDepth=1,groundType='leaves_thin'),m('leaves_strong',None,groundDepth=.6,groundType='leaves_strong')])
for k in('scraggly','scraggly_branches','m_scraggly_distant','fluffy'):del M[k]['translucentZWrite']
for k in('leaves_thin','leaves_strong'):del M[k]['version']
json.dump(M,open('plants.materials.json','w'),indent=1);print(len(M),'plant materials',sum(k.endswith('Map') for d in M.values() for s in d['Stages'] for k in s),'texture links')
