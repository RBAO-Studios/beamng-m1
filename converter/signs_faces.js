// Draws the sign faces used in the section with the three.js model's own signs.js. Usage: node signs_faces.js SRC list.json OUTDIR
const fs=require('fs'),path=require('path'),{chromium}=require(process.env.PW||'playwright');
(async()=>{const[SRC,LIST,OUT]=process.argv.slice(2),b=await chromium.launch(),p=await b.newPage(),L=JSON.parse(fs.readFileSync(LIST));
 await p.setContent('<html></html>');await p.addScriptTag({path:SRC+'/data/fonts.js'});
 await p.evaluate(async()=>{for(const k in M1DATA.fonts){const f=new FontFace(k,Uint8Array.from(atob(M1DATA.fonts[k]),c=>c.charCodeAt(0)));await f.load();document.fonts.add(f)}});
 await p.addScriptTag({path:SRC+'/js/signs.js'});
 const R=await p.evaluate(L=>L.map(s=>{const f=SignFaces.draw(s);return{w:f.w,h:f.h,pw:f.canvas.width,ph:f.canvas.height,png:f.canvas.toDataURL('image/png').split(',')[1]}}),L),o=[];
 R.forEach((r,i)=>{fs.writeFileSync(path.join(OUT,i+'.png'),Buffer.from(r.png,'base64'));o.push({...L[i],fw:r.w,fh:r.h,pw:r.pw,ph:r.ph})});fs.writeFileSync(OUT+'/faces.json',JSON.stringify(o));await b.close()})();
