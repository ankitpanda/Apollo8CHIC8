// Scientific plates. The photographs are placed in clipped viewports on the chart.
// Runs on the bundled data after timing.py, context.py and compare_frames.py.
const fs = require('fs'), path = require('path')
const {createCanvas, loadImage}=require('@napi-rs/canvas')
const dir=process.argv[2]||'results', out=process.argv[3]||'figures'
fs.mkdirSync(out,{recursive:true})
const read=name=>{
  const [header,...lines]=fs.readFileSync(path.join(dir,name+'.csv'),'utf8').trim().split(/\r?\n/)
  return lines.map(row=>Object.fromEntries(row.split(',').map((x,i)=>[header.split(',')[i],x!==''&&isFinite(+x)? +x:x])))
}
const obs=read('frame_comparison'), lakes=read('lakes').slice(0,5), edge=read('edge')
const W=1800, paper='#F8F6EF', ink='#102A34', dim='#435E64', sea='#086E74', red='#AB4223'
const gold='#FFBC56', light='#FAFAF4', pale='#C5DCDD', navy='#10282F', mint='#64E0D5', thin='#C5D3D1'
let C,g,H
function init(height,col=paper,w=W){
  H=height; C=createCanvas(w,H);g=C.getContext('2d');g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high';fill(0,0,w,H,col)
}
function fill(x,y,w,h,c){g.fillStyle=c;g.fillRect(x,y,w,h)}
function pathline(p,c=ink,w=3,dash=[],close=false){
  g.beginPath();p.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.setLineDash(dash)
  if(close){g.closePath();g.fillStyle=c;g.fill()}else{g.strokeStyle=c;g.lineWidth=w;g.stroke()}
  g.setLineDash([])
}
function line(x,y,a,b,c=ink,w=3,dash=[]){pathline([[x,y],[a,b]],c,w,dash)}
function dot(x,y,r,c,stroke=null,w=3){
  g.beginPath();g.arc(x,y,r,0,2*Math.PI)
  if(c){g.fillStyle=c;g.fill()} if(stroke){g.strokeStyle=stroke;g.lineWidth=w;g.stroke()}
}
function ring(x,y,r){dot(x,y,r,null,'#102633A6',7);dot(x,y,r,null,gold,4)}
function txt(x,y,s,size=34,c=ink,style='sans',align='left',max=1800){
  let family=style.includes('serif')?'"Georgia","DejaVu Serif",serif':style.includes('mono')?'"Consolas","DejaVu Sans Mono",monospace':'"Arial","Liberation Sans","DejaVu Sans",sans-serif'
  g.font=(style.includes('bold')?'bold ':'')+(style.includes('ital')?'italic ':'')+size+'px '+family
  g.fillStyle=c;g.textAlign=align;g.textBaseline='alphabetic'
  let width=g.measureText(s).width
  if(width>max+1|| (align==='left'&&x+width>C.width-10)||(align==='right'&&x-width<10)) console.log('Check text',s,Math.round(width),max)
  g.fillText(s,x,y,max)
}
function save(n){fs.writeFileSync(path.join(out,n+'.png'),C.toBuffer('image/png'))}
function head(topic,title,sub,dark=false){
  let a=dark?light:ink,b=dark?pale:dim,k=dark?gold:red
  txt(76,70,'NUKESLETTER    /    APOLLO 8',30,k,'mono bold')
  txt(1724,70,topic.toUpperCase(),30,b,'mono','right')
  line(76,98,1724,98,dark?'#496067':'#AEC3C3',2)
  txt(72,186,title,69,a,'serif bold','left',1660)
  txt(76,251,sub,39,b,'sans','left',1650)
}
function foot(source,dark=false){
  line(76,H-88,1724,H-88,dark?'#496067':'#AEC3C3',2)
  txt(76,H-35,source,28,dark?pale:dim,'sans','left',1648)
}
function clip(x,y,w,h){g.beginPath();g.rect(x,y,w,h);g.clip()}
function view(img,u,v,x,y,z,angle=180){
  g.save();g.translate(x,y);g.rotate(angle*Math.PI/180);g.scale(z,z)
  g.drawImage(img,-(u+.5),-(v+.5));g.restore()
}
function target(img,p,x,y,z){view(img,p.projected_x,p.projected_y,x,y,z/p.scale,180-p.clockwise_deg)}
function frame(img,cx,cy,z){view(img,4399-cx,4599-cy,0,0,z)}
function cover(img){
  init(1008,navy,1920)
  // Place the measured pixel directly so the leader is anchored to it.
  const x=623,y=181,z=1.04
  target(img,obs[0],x,y,z)
  ring(x,y,27)
  const u=1350,v=504,r=321
  pathline([[x+27,y],[895,y],[u-r*.80,v-r*.60]],gold,3)
  g.save();dot(u,v,r,navy);g.clip();target(img,obs[0],u,v,10*z);g.restore()
  dot(u,v,r,null,gold,4)
  txt(1350,133,'10× DETAIL',32,gold,'mono bold','center')
  txt(1350,901,'AS08-16-2650',39,light,'mono bold','center')
  save('01-Apollo-8-cover')
}
function strip(images){
  init(1030,navy)
  head('27 DEC 1968','The same spot in three exposures','Cloud patterns align the frames. The circles mark the same location in each view.',true)
  const s=528
  obs.forEach((p,i)=>{
    const x=76+i*560,y=309
    g.save();clip(x,y,s,s);target(images[i],p,x+s/2,y+s/2,6.3);g.restore()
    ring(x+s/2,y+s/2,77)
    txt(x+s/2,901,p.frame,42,light,'mono bold','center')
  })
  foot('NASA Johnson Space Center via Project Apollo Archive. Equal-scale details. The time between frames is unknown.',true)
  save('02-Three-exposures')
}
function labelline(pts){
  pathline(pts,'#10263399',7);pathline(pts,gold,3.6)
}
function geography(img){
  init(1240,navy)
  head('LANDMARKS','Five salt lakes in a single frame','The fit uses Australia and Earth’s sunlit edge. It excludes the bright spot.',true)
  const x=76,y=302,z=1.012
  const screen=(u,v)=>[x+(u-1650)*z,y+(v-1915)*z]
  g.save();clip(x,y,578,786);g.translate(x,y);frame(img,1650,1915,z);g.restore()
  for(let p of edge)dot(...screen(p.x_px,p.y_px),1.95,mint)
  const [fx,fy]=screen(1931,2000)
  ring(fx,fy,18);labelline([[fx+18,fy],[fx+57,fy-22],[fx+72,fy-22]])
  txt(fx+84,fy-10,'Spot',38,light,'bold')
  const [ax,ay]=screen(1800,2352)
  g.strokeStyle=gold;g.lineWidth=3;g.strokeRect(ax,ay,194*z,169*z)
  txt(ax+208,ay+117,'Australia',36,light,'bold')
  line(122,1046,170,1046,mint,5)
  txt(184,1058,'300 edge measurements',33,light,'sans')
  const qx=687,qy=302,sz=4.48
  const P=(u,v)=>[qx+(u-1772)*sz,qy+(v-2347)*sz]
  g.save();clip(qx,qy,1037,786);g.translate(qx,qy);frame(img,1772,2347,sz);g.restore()
  const config=[
    ['Mackay',1450,421,1],
    ['Disappointment',1090,384,-1],
    ['Gairdner',1285,1014,-1],
    ['Frome',1588,1000,1],
    ['Macleod',865,698,-1]
  ]
  lakes.forEach((p,i)=>{
    const [lab,lx,ly,sign]=config[i], [cx,cy]=P(p.measured_x,p.measured_y)
    const ex=lx-sign*13,ey=ly-12,angle=Math.atan2(ey-cy,ex-cx)
    labelline([[cx+24*Math.cos(angle),cy+24*Math.sin(angle)],[ex,ey]])
    ring(cx,cy,23)
    g.save();g.shadowColor='#0A2029';g.shadowBlur=10
    g.font='bold 37px Arial';const len=g.measureText(lab).width
    fill(lx-(sign===1?0:len)-9,ly-38,len+18,51,'#112A31EF')
    txt(lx,ly,lab,37,light,'bold',sign===1?'left':'right');g.restore()
  })
  foot('NASA Johnson Space Center, AS08-16-2650. Circles identify the bright patches used as lake centers. Detail at right.',true)
  save('04-Five-lakes')
}
function flight(){
  init(1052)
  head('TRAJECTORY','Working backward from reentry','NASA recorded position and velocity at entry. A model retraces the previous eight hours.')
  const p=read('path'),s=.01305,X=px=>1512-px*s,Y=py=>737-py*s
  const cx=1512,cy=737,R=6378.137*s
  g.save();dot(cx,cy,R,'#D4E6E2',sea,3);g.clip()
  for(const d of [.4,.76]){g.beginPath();g.ellipse(cx,cy,d*R,R,0,0,Math.PI*2);g.strokeStyle=sea;g.lineWidth=2;g.stroke()}
  for(const f of [-.6,-.3,0,.3,.6])line(cx-R,cy+R*f,cx+R,cy+R*f,sea,2)
  g.restore()
  pathline(p.map(r=>[X(r.x_km),Y(r.y_km)]),sea,7)
  const stamps=[0,9000,16200,23400,27000,29232.8]
  const tags=['≈07:30','10:00','12:00','14:00','15:00','15:37:13']
  for(let k=0;k<6;k++){
    const q=k===0?p[0]:p.find(v=>v.seconds_from_0730===stamps[k])
    const x=X(q.x_km),y=Y(q.y_km)
    dot(x,y,k===0||k===5?15:10,k===0||k===5?red:sea,paper,3)
    const tx=k===5?1718:x,ty=k===5?454:k===0?827:y-60
    if(k===5)pathline([[x,y-19],[x,ty+19],[tx,ty+19]],red,3)
    txt(tx,ty,tags[k],k===0||k===5?45:35,k===0||k===5?red:ink,'mono bold',k===0?'left':k===5?'right':'center')
    if(k===0)txt(tx,878,'Frame 2650',36,ink,'bold')
  }
  txt(1718,395,'Entry',38,ink,'bold','right')
  txt(cx,879,'Earth',37,ink,'bold','center')
  txt(84,416,'104,000 km',70,sea,'serif bold')
  txt(86,471,'from the test area at the time of the photograph',34,dim)
  txt(86,523,'Light travel time  ≈  0.35 seconds',34,dim)
  line(610,854,610+20000*s,854,dim,3)
  for(let i of [610,610+20000*s])line(i,843,i,865,dim,3)
  txt(610+10000*s,829,'20,000 km',29,dim,'mono','center')
  foot('27 December 1968, UTC. Path and Earth drawn to scale in the flight plane. NASA, Apollo 8 Mission Report, Table 6.9-IV.')
  save('03-Return-path')
}
function movement(){
  init(1030)
  head('IMAGE GEOMETRY','How far does a lake move in a minute?','Each square is one scan pixel wide. Arrows show the predicted shift in 60 seconds.')
  const points=read('movement'),z=263,yy=539
  points.forEach((p,i)=>{
    const x=240+i*330
    fill(x-z/2,yy-z/2,z,z,'#E3EEEA')
    g.strokeStyle='#93B2AC';g.lineWidth=2;g.strokeRect(x-z/2,yy-z/2,z,z)
    line(x-z/2,yy,x+z/2,yy,'#ADCCC6',2,[7,8])
    line(x,yy-z/2,x,yy+z/2,'#ADCCC6',2,[7,8])
    txt(x,365,p.lake,36,ink,'bold','center',325)
    const dx=(p.x60-p.x0)*z,dy=(p.y60-p.y0)*z
    const ax=x-dx/2,ay=yy-dy/2,bx=x+dx/2,by=yy+dy/2,ang=Math.atan2(dy,dx)
    line(ax,ay,bx-21*Math.cos(ang),by-21*Math.sin(ang),sea,9)
    dot(ax,ay,12,paper,sea,7)
    g.save();g.translate(bx,by);g.rotate(ang)
    pathline([[0,0],[-32,-17],[-32,17]],sea,1,[],true);g.restore()
    txt(x,748,p.shift_px.toFixed(2)+' px',44,sea,'mono bold','center')
  })
  txt(900,858,'Across all five lakes, the typical shift is about 0.70 pixels.',45,ink,'serif','center')
  foot('Frame 2650, Project Apollo Archive. Each arrow is centered for comparison. Camera roll and Earth’s outline are refitted.')
  save('05-One-minute')
}
const stamp=t=>new Date((27000+Math.round(t))*1000).toISOString().slice(11,19)
function scales(){
  init(1132)
  head('MODEL COMPARISON','A 0.6% scale change shifts the fit by 77 seconds','The low point of each curve gives the closest match to the five lakes.')
  let X=t=>160+1520*(t+60)/240, Y=d=>881-d*245
  txt(160,343,'Lake position error (RMS pixels)',32,dim,'bold')
  for(let d of [0,.5,1,1.5,2]){
    line(160,Y(d),1680,Y(d),d===0?dim:thin,d===0?3:2)
    txt(131,Y(d)+12,d.toFixed(1),34,dim,'mono','right')
  }
  for(let t of [-60,0,60,120,180]){
    line(X(t),881,X(t),898,dim,3)
    txt(X(t),945,'07:'+String(30+t/60),37,dim,'mono','center')
  }
  txt(1680,1000,'Exposure time (UTC)',32,dim,'bold','right')
  const rows=read('profile')
  for(const [i,model] of ['equal','flexible'].entries()){
    const pts=rows.filter(p=>p.model===model&&p.seconds_from_0730<=180).sort((a,b)=>a.seconds_from_0730-b.seconds_from_0730)
    const c=i?sea:red
    const lo=pts.reduce((a,b)=>a.lake_rms_px<b.lake_rms_px?a:b)
    const x=X(lo.seconds_from_0730),y=Y(lo.lake_rms_px)
    pathline(pts.map(t=>[X(t.seconds_from_0730),Y(t.lake_rms_px)]),c,8,i?[]:[21,11])
    line(x,y,x,Y(0),c,3,[5,6]);dot(x,y,15,c,paper,4)
    const tx=x
    txt(tx,453,i?'Flexible scale':'Equal scales',37,c,'bold','center')
    txt(tx,513,stamp(lo.seconds_from_0730),55,c,'mono bold','center')
    line(x,535,x,y-22,c,2,[6,9])
  }
  foot('Frame 2650. Each curve uses the same scan, lake centers and 30 km apparent edge height. The bright spot is excluded.')
  save('06-Scale-and-time')
}
function variations(){
  init(1120)
  head('SENSITIVITY','One exposure, 288 estimates','Each dot shows a fit to the same frame. The estimates span more than four minutes.')
  const rows=read('sensitivity'), x=t=>170+(t+60)*1500/300, ref=read('path')[0].seconds_from_0730
  const L=160,R=1680
  for(let s=-60;s<=240;s+=60){
    line(x(s),380,x(s),845,thin,2)
    txt(x(s),905,'07:'+String(30+s/60),37,dim,'mono','center')
  }
  line(x(ref),370,x(ref),845,ink,3,[9,8])
  txt(x(ref),343,'Reference  '+stamp(ref),36,ink,'bold','center')
  for(const [i,model] of ['flexible','equal'].entries()){
    const base= i?825:585, color=i?red:sea
    const arr=rows.filter(r=>r.scale===model).map(r=>r.seconds_from_0730).sort((a,b)=>a-b)
    const levels=[]
    for(const time of arr){
      const xx=x(time);let j=0
      while(levels[j]!==undefined && xx-levels[j]<14.5)j++
      levels[j]=xx;dot(xx,base-j*15,6.5,color)
    }
    console.log('Dot rows',model,levels.length)
    const tx=i?198:1250
    txt(tx,base-85,i?'Equal scales':'Flexible scale',41,color,'bold')
    txt(tx,base-33,'144 estimates',33,dim)
    line(L,base+15,R,base+15,dim,2)
  }
  const rms=Math.sqrt(rows.reduce((a,b)=>a+(b.seconds_from_0730-ref)**2,0)/rows.length)
  txt(900,986,'RMS difference from the reference fit   ≈   '+rms.toFixed(1)+' seconds',43,ink,'serif','center')
  foot('27 December 1968, UTC. Varying the scan, scale model, lake window, edge height, color channel and edge width.')
  save('07-Timing-spread')
}
function pulse(){
  init(1020)
  head('THERMAL LIGHT','How long is the thermal pulse?','For a three-megaton airburst, the second pulse dominates the thermal radiation.')
  const x=t=>116+t*1550/20
  line(116,574,1666,574,thin,14)
  line(116,574,x(14.13),574,red,14)
  for(const n of [0,5,10,15,20]){
    line(x(n),589,x(n),607,dim,3)
    txt(x(n),654,n+' s',36,dim,'mono','center')
  }
  for(const [t,tag,what] of [[1.412,'1.4 seconds','Second thermal peak'],[14.13,'14 seconds','About 80% of thermal energy emitted']]){
    const xx=x(t)
    line(xx,485,xx,573,red,3)
    dot(xx,573,14,red,paper,3)
    txt(t<4?xx-10:xx,408,tag,55,red,'serif bold',t<4?'left':'center')
    txt(t<4?xx-10:xx,464,what,36,ink,'bold',t<4?'left':'center')
  }
  txt(887,722,'Time since detonation',35,dim,'bold','center')
  txt(900,840,'Whether the film could still pick out the glow is a separate question.',43,ink,'serif','center')
  foot('Low-altitude airburst below 15,000 ft. Glasstone and Dolan, The Effects of Nuclear Weapons, §§7.85–7.86.')
  save('08-Thermal-pulse')
}
function site(img){
  init(1180,navy)
  const rows=read('site_sensitivity'), offsets=rows.map(r=>r.offset_px)
  const range=Math.min(...offsets).toFixed(2)+' to '+Math.max(...offsets).toFixed(2)
  head('LOCATION CHECK','Where does Lop Nur fall in the picture?','Across six fits, the projected location falls '+range+' pixels from the spot.',true)
  g.save();clip(76,331,680,680);target(img,obs[0],416,671,13.6);g.restore()
  ring(416,671,88)
  line(120,948,256,948,light,5)
  for(const k of [120,256])line(k,938,k,958,light,4)
  txt(188,919,'10 pixels',32,light,'mono','center')
  const x0=1114,y0=673,z=155
  for(let k=-1;k<=3;k++)line(x0+k*z,y0-2*z,x0+k*z,y0+2*z,'#486167',2)
  for(let k=-2;k<=2;k++)line(x0-z,y0+k*z,x0+3*z,y0+k*z,'#486167',2)
  dot(x0,y0,14,light,navy,3)
  txt(x0-25,y0+10,'Spot',33,light,'bold','right')
  for(const [i,m] of ['flexible','equal'].entries()){
    const c=i?gold:mint,xx=i?1320:878
    const pts=rows.filter(r=>r.model===m).map(r=>[x0+(r.x-1931)*z,y0+(r.y-2000)*z])
    pathline(pts,c,3,i?[9,8]:[])
    function symbol(x,y){
      if(i){fill(x-13,y-13,26,26,navy);fill(x-10,y-10,20,20,c)}
      else dot(x,y,12,c,navy,3)
    }
    symbol(xx,307);txt(xx+29,318,i?'Equal scales':'Flexible scale',35,c,'bold')
    pts.forEach(([x,y],k)=>{
      symbol(x,y)
      const right=i||k===2
      txt(x+(right?23:-23),y+11,[15,30,45][k]+' km',32,c,'mono bold',right?'left':'right')
    })
  }
  txt(1268,1046,'Each grid square is one scan pixel wide.',34,pale,'sans','center')
  foot('AS08-16-2650, NASA JSC. Labels give the assumed height of Earth’s visible edge. Test-area proxy at 40.8° N, 89.8° E.',true)
  save('09-Lop-Nur')
}
async function main(){
  const images=await Promise.all(obs.map(p=>loadImage(path.join('images',p.frame+'.jpg'))))
  cover(images[0]);strip(images);geography(images[0]);flight();movement();scales();variations();pulse();site(images[0])
}
main().catch(e=>{console.error(e);process.exitCode=1})
