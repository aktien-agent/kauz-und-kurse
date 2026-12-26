// bild.js <bauordner>            -> bild.mp4 (4 parallele Browser)
// bild.js <bauordner> --vorschau -> ein Standbild je Einstellung
// bild.js <bauordner> --titelbild -> Titelbild 1280 x 720 (lange Videos)
// bild.js --marke <ordner>       -> Profilbild und Kanalbanner
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),{spawn}=require('child_process');
const FPS=30,N=4,U='file://'+path.join(__dirname,'index.html');
const auf=async(b,w=1080,h=1920,tl)=>{const p=await b.newPage({viewport:{width:w,height:h}});p.on('pageerror',e=>{console.error('FEHLER',e.message);process.exit(1)});await p.goto(U);await p.evaluate(async t=>{await Promise.all(['800 20px Inter','600 20px "Inter Display"','800 20px "Inter Display"'].map(f=>document.fonts.load(f)));if(t)t.format=='lang'?(flaeche(1920,1080),initQuer(t)):init(t)},tl);return p};
(async()=>{const [a,b2]=process.argv.slice(2);
 if(a=='--marke'){const b=await chromium.launch();let p=await auf(b,1024,1024);await p.evaluate(()=>profil());await p.screenshot({path:b2+'/profilbild.png'});p=await auf(b,2560,1440);await p.evaluate(()=>banner());await p.screenshot({path:b2+'/banner.png'});return b.close()}
 if(b2=='--titelbild'){const b=await chromium.launch(),p=await auf(b,1280,720);await p.evaluate(o=>titelbild(o),JSON.parse(fs.readFileSync(a+'/folge.json')).titelbild);await p.screenshot({path:a+'/titelbild.jpg',type:'jpeg',quality:92});return b.close()}
 const tl=JSON.parse(fs.readFileSync(a+'/zeitplan.json'));tl.fakten=JSON.parse(fs.readFileSync(a+'/folge.json')).fakten;const Q=tl.format=='lang',B=Q?1920:1080,H=Q?1080:1920,S=Q?'seekQuer':'seek';const F=Math.round(tl.duration*FPS);
 if(b2=='--vorschau'){fs.rmSync(a+'/v',{recursive:true,force:true});fs.mkdirSync(a+'/v');const b=await chromium.launch(),p=await auf(b,B,H,tl);let i=0;for(const s of tl.scenes){await p.evaluate(([f,t])=>window[f](t),[S,s.start+(s.end-s.start)*.75]);await p.screenshot({path:`${a}/v/${String(i++).padStart(2,'0')}.png`})}return b.close()}
 await Promise.all([...Array(N).keys()].map(async n=>{const b=await chromium.launch(),p=await auf(b,B,H,tl),z=Math.floor(F*(n+1)/N);
  const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',FPS,'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-threads','1',`${a}/p${n}.mp4`],{stdio:['pipe','inherit','inherit']});
  let bild=null;for(let f=Math.floor(F*n/N);f<z;f++){// Lange Videos: außerhalb der Einblendungen reicht jedes zweite Bild neu (halbiert die Rechenzeit)
   const t=f/FPS,sz=Q&&tl.scenes.find(s=>t<s.end);if(!bild||!sz||t-sz.start<.7||f%2==0){await p.evaluate(([f,t])=>window[f](t),[S,t]);bild=await p.screenshot({type:'jpeg',quality:92})}
   if(!ff.stdin.write(bild))await new Promise(r=>ff.stdin.once('drain',r))}
  ff.stdin.end();const c=await new Promise(r=>ff.on('close',r));if(c)process.exit(1);await b.close()}));
 fs.writeFileSync(a+'/teile.txt',[...Array(N).keys()].map(n=>`file p${n}.mp4`).join('\n'))})()
