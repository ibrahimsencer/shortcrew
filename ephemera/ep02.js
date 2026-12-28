// Episode 2: why is the nazar bead a blue eye? Sources: en.wikipedia.org/wiki/Nazar_(amulet)
const bead=(u,c)=>[[230,'#2F5E8C'],[150,'#F4EFE7'],[100,'#7FB2E0'],[48,'#0D0B09']].map(([r,f],i)=>`<circle cx="540" cy="1410" r="${r*c(.4+u*1.5-i*.15)}" fill="${f}"/>`).join('')+'<circle cx="520" cy="1390" r="11" fill="#F4EFE7"/>';
module.exports={num:'02',dur:27,ping:true,knocks:[.3,4,8.2,13,17,20.6,23.6],
 beats:[
  [0,88,['That eye on','the door.','Why is it blue?'],'bead'],
  [4,66,['The belief: an','envious look can','harm you. The bead','draws it to itself.'],'watch'],
  [8.2,66,['At Tell Brak, Syria,','eye figures over','5,000 years old','were found. Their link','to the bead is debated.'],'idols'],
  [13,66,['One view traces','the blue to ancient','Egyptian glazes.','Glass eye beads are','thousands of years old.'],'beads'],
  [17,66,['In Turkey, makers','in Görece, near İzmir,','still shape them','one by one over fire.'],'fire'],
  [20.6,76,['If it cracks,','they say:','“It took the hit.”'],'crack'],
  [23.6,80,['When did you','last feel the','evil eye?'],'bead']],
 arts:{
  bead,
  watch:(u,c,d)=>d('M250 1410Q540 1200 830 1410Q540 1620 250 1410',0,'#F4EFE7',4)+`<circle cx="${540+Math.sin(u*1.8)*70}" cy="1410" r="70" stroke="#4C80B0" stroke-width="6"/><circle cx="${540+Math.sin(u*1.8)*70}" cy="1410" r="26" fill="#F4EFE7"/>`,
  idols:(u,c,d)=>[300,540,780].map((x,i)=>d(`M${x-60} 1590L${x-22} 1400Q${x-75} 1380 ${x-60} 1320Q${x-35} 1270 ${x} 1330Q${x+35} 1270 ${x+60} 1320Q${x+75} 1380 ${x+22} 1400L${x+60} 1590Z`,i*.35)+`<g fill="#F4EFE7" opacity="${c(u-1-i*.35)}"><circle cx="${x-32}" cy="1335" r="14"/><circle cx="${x+32}" cy="1335" r="14"/></g>`).join(''),
  beads:(u,c,d)=>d('M190 1290Q540 1480 890 1290',0,'#F4EFE7')+[260,400,540,680,820].map((x,i)=>{const p=(x-190)/700,y=1290+380*p*(1-p)+55,o=c((u-.4-i*.25)*3);return `<g opacity="${o}">`+[[52,'#2F5E8C'],[33,'#F4EFE7'],[22,'#7FB2E0'],[10,'#0D0B09']].map(([r,f])=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${f}"/>`).join('')+'</g>'}).join(''),
  fire:(u,c,d)=>[0,1,2].map(i=>{const w=Math.sin(u*7+i*2)*18,x=440+i*100;return d(`M${x} 1640C${x-80} 1580 ${x-30+w} 1520 ${x+w} ${1450-(i==1?60:0)}C${x+20} 1540 ${x+80} 1580 ${x} 1640`,i*.2)}).join('')+d('M820 1180L580 1340',.5,'#F4EFE7',8)+`<circle cx="555" cy="1357" r="${44*c(u)}" fill="#2F5E8C" stroke="#7FB2E0" stroke-width="5"/>`,
  crack:(u,c,d)=>eval('('+ARTS.bead+')')(9,c)+d('M600 1185L545 1290L590 1360L520 1430L560 1520L505 1640',1,'#0D0B09',11)+d('M600 1185L545 1290L590 1360L520 1430L560 1520L505 1640',1,'#F4EFE7',3)
 }};
