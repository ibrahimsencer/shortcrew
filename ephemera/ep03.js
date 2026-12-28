// Episode 3: why seven years for a broken mirror? Sources: snopes.com/fact-check/breaking-a-mirror/
const frame='<ellipse cx="540" cy="1410" rx="170" ry="240" stroke="#F4EFE7" stroke-width="6"/><ellipse cx="540" cy="1410" rx="150" ry="220" stroke="#4C80B0" stroke-width="2.5"/>';
const CR=['M540 1390L470 1290L450 1180','M540 1390L640 1320L690 1230','M540 1390L600 1500L580 1645','M540 1390L440 1460L385 1500','M540 1390L530 1260L560 1175'];
module.exports={num:'03',dur:25,ping:true,knocks:[.8,4.2,8.6,12.8,17.4,21.5],
 beats:[
  [0,88,['A mirror breaks.','Why exactly','seven years?'],'break'],
  [4.2,66,['An old belief says','your reflection holds','a piece of your soul.'],'soul'],
  [8.6,66,['Break the mirror','and that piece','is harmed too.'],'shards'],
  [12.8,66,['The seven is often','traced to Rome:','life was said to renew','every seven years.'],'seven'],
  [17.4,66,['There is no','solid proof.','The story','lives on.'],'scroll'],
  [21.5,80,['Would you look','into a broken','mirror?'],'break']],
 arts:{
  break:`(u,c,d)=>'${frame}'+${JSON.stringify(CR)}.map((p,i)=>d(p,.6+i*.05,'#F4EFE7',4)).join('')`,
  soul:`(u,c,d)=>{const f=(o,x)=>'<g opacity="'+o+'" transform="translate('+x+' 0)" stroke="#F4EFE7" stroke-width="4"><circle cx="540" cy="1340" r="55"/><path d="M450 1540Q455 1420 540 1420Q625 1420 630 1540"/></g>';return '${frame}'+f(c(u),0)+f(.35*c(u-1),Math.sin(u*2)*28)}`,
  shards:`(u,c,d)=>[['500,1200 590,1260 520,1330',-90,-40],['610,1330 680,1420 590,1450',100,-10],['430,1370 520,1420 450,1500',-110,40],['540,1470 620,1560 510,1600',60,70],['540,1340 580,1400 520,1410',0,0]].map(([p,x,y],i)=>{const k=c(u/2);return '<polygon points="'+p+'" transform="translate('+x*k+' '+y*k+')" stroke="#7FB2E0" stroke-width="3" fill="#2F5E8C" fill-opacity=".35"/>'}).join('')`,
  seven:`(u,c,d)=>'<circle cx="540" cy="1410" r="190" stroke="#4C80B0" stroke-width="2.5"/>'+[0,1,2,3,4,5,6].map(i=>{const a=i/7*6.283-1.571;return '<circle cx="'+(540+190*Math.cos(a))+'" cy="'+(1410+190*Math.sin(a))+'" r="26" fill="#F4EFE7" opacity="'+c((u-i*.4)*4)+'"/>'}).join('')+'<text x="540" y="1460" font-family="Georgia" font-size="150" fill="#F4EFE7" text-anchor="middle">7</text>'`,
  scroll:`(u,c,d)=>d('M330 1270H750M330 1270C280 1270 280 1340 330 1340V1560H750V1270',0,'#F4EFE7',4)+[1360,1420,1480].map((y,i)=>d('M380 '+y+'H700',.4+i*.3)).join('')+'<text x="540" y="1545" font-family="Georgia" font-size="60" fill="#7FB2E0" text-anchor="middle" opacity="'+c(u-1.6)+'">?</text>'`
 }};
