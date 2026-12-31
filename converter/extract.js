// Unpack a section of the three.js M1 data to plain binaries for the BeamNG converter.
const fs=require('fs'),z=require('zlib'),path=require('path');global.window=global;
const SRC=process.argv[2],OUT=process.argv[3];fs.mkdirSync(OUT,{recursive:true});
for(const f of['base','b2','b3','roads'])(0,eval)(fs.readFileSync(path.join(SRC,'data',f+'.js'),'utf8'));
const D=M1DATA,TI=D.info,inf=s=>z.inflateSync(Buffer.from(s,'base64'));
const RI=JSON.parse(inf(D.roadIndex));
const r=inf(D.roads),n=r.length/4,o=Buffer.alloc(r.length);for(let k=0;k<4;k++)for(let i=0;i<n;i++)o[i*4+k]=r[k*n+i];
fs.writeFileSync(OUT+'/roads.bin',o);
fs.writeFileSync(OUT+'/index.json',JSON.stringify(RI));fs.writeFileSync(OUT+'/info.json',JSON.stringify(TI));
const TS=TI.ts,N1=TS+1,NN=N1*N1,X0=-6000,X1=12500,Y0=-4500,Y1=19000;
const tiles=[],bufs=[];
for(const b of['base','b2','b3']){const p=D[b],raw=inf(p.t),nT=p.i.length/3,tot=nT*NN;fs.writeFileSync(OUT+'/'+b+'.jpg',Buffer.from(p.g,'base64'));
 for(let t=0;t<nT;t++){const[l,ix,iy]=p.i.slice(t*3,t*3+3),s=TI.s0*2**l,x=TI.ox+ix*s,y=TI.oy+iy*s;if(x>X1||x+s<X0||y>Y1||y+s<Y0)continue;
  const a=new Int16Array(NN),q0=t*NN;for(let j=0,q=0;j<N1;j++)for(let i=0;i<N1;i++,q++){const v=raw[q0+q]|raw[tot+q0+q]<<8,d=(v>>>1)^-(v&1);a[q]=d+(i?a[q-1]:0)+(j?a[q-N1]:0)-(i&&j?a[q-N1-1]:0)}
  tiles.push([l,ix,iy]);bufs.push(Buffer.from(a.buffer))}}
fs.writeFileSync(OUT+'/tiles.json',JSON.stringify(tiles));fs.writeFileSync(OUT+'/tiles.bin',Buffer.concat(bufs));
const c={};tiles.forEach(t=>c[t[0]]=(c[t[0]]||0)+1);console.log(tiles.length,c,TI.base,TI.bands[2],TI.bands[3]);
