// Ephemera "Kökenler". node kokenler.js [outDir] [--stills]   (episode 1 is built in; EP=./ep02.js for another)
const fs=require('fs'),path=require('path'),{spawn,execFileSync}=require('child_process'),{chromium}=require('playwright');
const out=path.resolve(process.argv[2]||'out');fs.mkdirSync(out,{recursive:true});
const EP=process.env.EP?require(path.resolve(process.env.EP)):{};
const NUM=EP.num||'01',ARTS=EP.arts||{},FPS=30,DUR=EP.dur||24;
// [start, size, lines, art]
const BEATS=EP.beats||[
 [0,96,['You knocked','on wood.','','But who were','you telling?'],'knock'],
 [3.5,66,['One story says','spirits lived','in trees, and a','knock asked them','for protection.'],'tree'],
 [7.8,66,['Another says','people made noise','so that bad luck','could not hear.'],'waves'],
 [11.4,66,['Folklorist','Steve Roud links it','to a 19th-century','children’s game:','whoever touched','wood was safe.'],'chase'],
 [16.8,76,['Nobody knows','for sure.','','But your hand','will still reach','for it.'],'knock'],
 [21,96,['Which one would','you believe?'],'knock']];
const KNOCKS=EP.knocks||[.3,.55,.8,3.5,7.8,11.4,18.9,19.15,19.4,21];
// runs in the page
function draw(t,BEATS,KNOCKS,NUM,ARTS){
 const c=x=>Math.max(0,Math.min(1,x));let i=BEATS.length-1;while(BEATS[i][0]>t)i--;
 const [s,size,lines,art]=BEATS[i],u=t-s,end=i<BEATS.length-1?BEATS[i+1][0]:1e9,fade=c((end-t)/.3);
 let y=330,text='';lines.forEach((l,n)=>{if(!l){y+=size*.6;return}const a=i?c((u-n*.22)/.4):1;
  text+=`<text x="120" y="${y+(1-a)*18}" font-size="${size}" opacity="${a*fade}">${l}</text>`;y+=size*1.28});
 const d=(p,delay=0,col='#4C80B0',w=3)=>`<path d="${p}" pathLength="1" stroke="${col}" stroke-width="${w}" stroke-dasharray="1 1" stroke-dashoffset="${1-c((u-delay)/1.1)}" opacity="${c((u-delay)*8)}"/>`;
 let g='';
 if(art==='knock'){for(let k=1;k<=9;k++)g+=`<ellipse cx="540" cy="1400" rx="${k*34}" ry="${k*15}" stroke="#4C80B0" stroke-width="2.5" opacity=".5"/>`;}
 if(art==='tree'){g+=d('M500 1630C515 1540 505 1480 520 1420M580 1630C565 1540 575 1480 560 1420',0)+d('M520 1420C470 1400 440 1350 400 1340M560 1420C610 1390 640 1340 690 1330M540 1430C540 1360 520 1310 540 1260',.3)+
   d('M400 1340C300 1330 320 1220 420 1230C420 1150 560 1140 590 1200C680 1160 770 1240 700 1300C760 1360 660 1400 620 1370',.6);
  const e=c((u-1.8)/.5)*(Math.abs(u-3)<.09?.1:1);g+=`<g fill="#F4EFE7" opacity="${e}"><ellipse cx="524" cy="1500" rx="7" ry="11"/><ellipse cx="556" cy="1500" rx="7" ry="11"/></g>`}
 if(art==='waves'){g+=`<circle cx="330" cy="1400" r="14" fill="#F4EFE7"/>`;for(let k=0;k<6;k++){const p=(u*.55+k/6)%1,r=40+p*440;
   g+=`<path d="M${330+r*.5} ${1400-r*.62}A${r*.8} ${r*.8} 0 0 1 ${330+r*.5} ${1400+r*.62}" stroke="#4C80B0" stroke-width="3" opacity="${(1-p)*c(u)}"/>`}}
 if(art==='chase'){const p=c(u/3.4),q=c((u-.5)/3.6),x=200+p*520,yy=1520-Math.sin(p*9)*60-p*120;
  g+=`<rect x="720" y="1290" width="150" height="230" stroke="#F4EFE7" stroke-width="3"/><path d="M742 1340C780 1325 820 1355 850 1338M742 1400C780 1385 820 1415 850 1398M742 1460C780 1445 820 1475 850 1458" stroke="#4C80B0" stroke-width="2.5"/>`+
  `<circle cx="${x}" cy="${yy}" r="22" fill="#F4EFE7"/><circle cx="${170+q*430}" cy="${1520-Math.sin(q*9-1)*60-q*110}" r="28" stroke="#4C80B0" stroke-width="5"/>`}
 if(ARTS[art])g+=eval('('+ARTS[art]+')')(u,c,d,t);
 let ring='';for(const k of KNOCKS){const a=t-k;if(a<0||a>1.1||art!=='knock')continue;for(let n=0;n<3;n++){const p=c((a-n*.1)/1);if(p<=0)continue;
   ring+=`<ellipse cx="540" cy="1400" rx="${20+p*400}" ry="${9+p*176}" stroke="#F4EFE7" stroke-width="${5*(1-p)+1}" opacity="${1-p}"/>`}
  ring+=`<circle cx="540" cy="1400" r="${9+22*Math.max(0,1-a*5)}" fill="#F4EFE7"/>`}
 const grain=[1180,1220,1600,1640].map(v=>`<path d="M190 ${v}C380 ${v-22} 640 ${v+24} 890 ${v-6}"/>`).join('');
 document.body.innerHTML=`<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#111C2A"/><stop offset="1" stop-color="#0D0B09"/></linearGradient>
<pattern id="p" width="44" height="44" patternUnits="userSpaceOnUse"><path d="M0 44L44 0" stroke="#2F5E8C" stroke-opacity=".13"/></pattern></defs>
<rect width="1080" height="1920" fill="url(#g)"/><rect width="1080" height="1920" fill="url(#p)"/>
<circle cx="${960-t*5}" cy="${250+t*4}" r="300" fill="#2F5E8C" opacity=".17"/>
<rect x="60" y="60" width="960" height="1800" fill="none" stroke="#2F5E8C" stroke-opacity=".34" stroke-width="2"/>
<text x="120" y="180" font-family="Helvetica,Arial,sans-serif" font-size="28" letter-spacing="8" fill="#4C80B0">ORIGINS · ${NUM}</text>
<g font-family="Georgia,'Times New Roman',serif" fill="#F4EFE7">${text}</g>
<g fill="none"><rect x="160" y="1130" width="760" height="560" stroke="#4C80B0" stroke-width="2.5" opacity=".8"/><g stroke="#4C80B0" stroke-width="2.5" opacity=".4">${grain}</g><g opacity="${fade}">${g}</g>${ring}</g>
<text x="120" y="1790" font-family="Helvetica,Arial,sans-serif" font-size="30" letter-spacing="9" fill="#F4EFE7" fill-opacity=".55">EPHEMERA</text></svg>`;
}
// wood knocks over a quiet A-minor pad, synthesised here
function wav(file){const R=48000,N=DUR*R,a=new Float64Array(N);let seed=7;const rnd=()=>(seed=(seed*16807)%2147483647)/1073741824-1;
 for(const [f,v] of [[110,.05],[164.81,.035],[220,.025],[261.63,.018],[329.63,.01]])for(let i=0;i<N;i++){const t=i/R;
  a[i]+=(process.env.MUSIC?0:v)*Math.sin(2*Math.PI*f*t)*(.75+.25*Math.sin(2*Math.PI*(.07+f/4000)*t))*Math.min(1,t/1.5,(DUR-t)/2)}
 for(const k of KNOCKS){let lp=0;if(EP.ping){for(let j=0;j<R*1.6;j++){const t=j/R,i=Math.round(k*R)+j;if(i>=N)break;
  for(const [f,v,dk] of [[880,.2,4],[2093,.07,7],[1318.5,.09,5]])a[i]+=v*Math.sin(2*Math.PI*f*t)*Math.exp(-t*dk)*Math.min(1,t/.002)}continue}for(let j=0;j<R*.25;j++){const t=j/R,i=Math.round(k*R)+j;if(i>=N)break;lp+=(rnd()-lp)*.25;
  a[i]+=Math.min(1,t/.001)*(.45*Math.sin(2*Math.PI*190*t)*Math.exp(-t*30)+.3*Math.sin(2*Math.PI*437*t)*Math.exp(-t*45)+.14*Math.sin(2*Math.PI*910*t)*Math.exp(-t*70)+.5*lp*Math.exp(-t*160))}}
 const b=Buffer.alloc(44+N*2);b.write('RIFF');b.writeUInt32LE(36+N*2,4);b.write('WAVEfmt ',8);b.writeUInt32LE(16,16);b.writeUInt16LE(1,20);b.writeUInt16LE(1,22);
 b.writeUInt32LE(R,24);b.writeUInt32LE(R*2,28);b.writeUInt16LE(2,32);b.writeUInt16LE(16,34);b.write('data',36);b.writeUInt32LE(N*2,40);
 for(let i=0;i<N;i++)b.writeInt16LE(Math.round(Math.max(-1,Math.min(1,a[i]))*32767),44+i*2);fs.writeFileSync(file,b)}
(async()=>{const br=await chromium.launch(),p=await br.newPage({viewport:{width:1080,height:1920}});await p.setContent('<body style="margin:0">');
 const at=async t=>{await p.evaluate(`(${draw})(${t},${JSON.stringify(BEATS)},${JSON.stringify(KNOCKS)},'${NUM}',${JSON.stringify(Object.fromEntries(Object.entries(ARTS).map(([k,f])=>[k,f.toString()])))})`);return p.screenshot({type:'jpeg',quality:92})};
 if(process.argv.includes('--stills')){const f=BEATS.slice(1,7).map((b,i)=>((BEATS[i+1]?BEATS[i+1][0]:DUR)-.6));for(let i=0;i<f.length;i++)fs.writeFileSync(`${out}/s${i}.jpg`,await at(f[i]));
  execFileSync('ffmpeg',['-v','error','-y','-i',`${out}/s%d.jpg`,'-vf','scale=360:-1,tile=3x2',`-frames:v`,'1',`${out}/sheet.jpg`])}
 else{wav(`${out}/a.wav`);const mp4=`${out}/ephemera-kokenler-${NUM}.mp4`;
  const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',FPS,'-i','-','-i',`${out}/a.wav`,...(process.env.MUSIC?['-i',process.env.MUSIC,'-filter_complex',`[2:a]loudnorm=I=-18:TP=-3,afade=t=out:st=${DUR-2}:d=2[m];[1:a]volume=.6[s];[m][s]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=.84:level=false[x]`,'-map','0:v','-map','[x]']:['-af','loudnorm=I=-16:TP=-1.5']),'-ar','48000','-c:v','libx264','-pix_fmt','yuv420p','-crf','19','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',mp4].map(String),{stdio:['pipe','inherit','inherit']});
  for(let i=0;i<DUR*FPS;i++){if(!ff.stdin.write(await at(i/FPS)))await new Promise(r=>ff.stdin.once('drain',r))}ff.stdin.end();
  await new Promise(r=>ff.on('close',r));console.log(mp4)}
 await br.close()})();
