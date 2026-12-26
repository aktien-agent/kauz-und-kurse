// bild.js <bauordner>            -> bild.mp4 (4 parallele Browser)
// bild.js <bauordner> --vorschau -> ein Standbild je Einstellung
// bild.js --marke <ordner>       -> Profilbild und Kanalbanner
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),{spawn}=require('child_process');
const FPS=30,N=4,U='file://'+path.join(__dirname,'index.html');
const auf=async(b,w=1080,h=1920,tl)=>{const p=await b.newPage({viewport:{width:w,height:h}});p.on('pageerror',e=>{console.error('FEHLER',e.message);process.exit(1)});await p.goto(U);await p.evaluate(async t=>{await Promise.all(['800 20px Inter','600 20px "Inter Display"','800 20px "Inter Display"'].map(f=>document.fonts.load(f)));if(t)init(t)},tl);return p};
(async()=>{const [a,b2]=process.argv.slice(2);
 if(a=='--marke'){const b=await chromium.launch();let p=await auf(b,1024,1024);await p.evaluate(()=>profil());await p.screenshot({path:b2+'/profilbild.png'});p=await auf(b,2560,1440);await p.evaluate(()=>banner());await p.screenshot({path:b2+'/banner.png'});return b.close()}
 const tl=JSON.parse(fs.readFileSync(a+'/zeitplan.json'));tl.fakten=JSON.parse(fs.readFileSync(a+'/folge.json')).fakten;const F=Math.round(tl.duration*FPS);
 if(b2=='--vorschau'){fs.rmSync(a+'/v',{recursive:true,force:true});fs.mkdirSync(a+'/v');const b=await chromium.launch(),p=await auf(b,1080,1920,tl);let i=0;for(const s of tl.scenes){await p.evaluate(t=>seek(t),s.start+(s.end-s.start)*.75);await p.screenshot({path:`${a}/v/${String(i++).padStart(2,'0')}.png`})}return b.close()}
 await Promise.all([...Array(N).keys()].map(async n=>{const b=await chromium.launch(),p=await auf(b,1080,1920,tl),z=Math.floor(F*(n+1)/N);
  const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',FPS,'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-threads','1',`${a}/p${n}.mp4`],{stdio:['pipe','inherit','inherit']});
  for(let f=Math.floor(F*n/N);f<z;f++){await p.evaluate(t=>seek(t),f/FPS);if(!ff.stdin.write(await p.screenshot({type:'jpeg',quality:92})))await new Promise(r=>ff.stdin.once('drain',r))}
  ff.stdin.end();const c=await new Promise(r=>ff.on('close',r));if(c)process.exit(1);await b.close()}));
 fs.writeFileSync(a+'/teile.txt',[...Array(N).keys()].map(n=>`file p${n}.mp4`).join('\n'))})()
