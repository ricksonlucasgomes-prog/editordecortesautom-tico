(function(){var L=[];var P=app.project;var c=null,vid=null,deg=null;for(var i=1;i<=P.numItems;i++){var it=P.item(i);if(it instanceof CompItem&&it.name=="__COMP__")c=it;}
for(var j=c.numLayers;j>=1;j--){var l=c.layer(j);if(l.name.indexOf("BROLL")==0||l.name.indexOf("OBJETO")==0||l.name.indexOf("SPLIT")==0)l.remove();}
var gr=null,cam=null;for(var j=1;j<=c.numLayers;j++){if(c.layer(j).name=="VIDEO rastreado")vid=c.layer(j);if(c.layer(j).name=="DEGRADE inferior")deg=c.layer(j);if(c.layer(j).name=="DYN calor")gr=c.layer(j);if(c.layer(j).name=="DYN camera viva")cam=c.layer(j);}
var D="__DIR__";
var INK=[11/255,11/255,16/255],CREAM=[245/255,242/255,234/255],GOLD=__ACCENT__;
// tipos: "split" = foto na largura toda em cima, a pessoa desce para baixo (sem ampliar a foto)
//        "full"  = foto em tela cheia com câmera passeando (só foto grande) [arq,t0,t1,"full",x0,x1]
var B=__B__;
var fol=null;for(var i=1;i<=P.numItems;i++){if(P.item(i) instanceof FolderItem&&P.item(i).name=="Broll")fol=P.item(i);}if(!fol)fol=P.items.addFolder("Broll");
function T(l){return l.property("ADBE Transform Group");}
function src(n){for(var i=1;i<=P.numItems;i++){var it=P.item(i);if(it instanceof FootageItem&&it.name==n)return it;}var s=P.importFile(new ImportOptions(new File(D+n)));s.parentFolder=fol;return s;}
function blink(l,a,b){var o=T(l).property("ADBE Opacity");o.setValueAtTime(a,0);o.setValueAtTime(a+0.034,100);o.setValueAtTime(a+0.067,25);o.setValueAtTime(a+0.1,100);o.setValueAtTime(b-0.05,100);o.setValueAtTime(b,0);}
function ez(p){var e=new KeyframeEase(0,80);for(var k=1;k<=p.numKeys;k++){try{var n=p.value.length;var a=(p.isSpatial||!n)?[e]:(n==3?[e,e,e]:[e,e]);p.setTemporalEaseAtKey(k,a,a);}catch(er){}}}
for(var k=0;k<B.length;k++){var b=B[k];var s0=src(b[0]);var t0=b[1],t1=b[2];
 var ly=c.layers.add(s0);ly.name="BROLL "+(k+1);if(cam)ly.moveBefore(cam);else ly.moveAfter(gr||deg); /* edicao dinamica: logo acima da camera viva, abaixo dos objetos e da cor */ly.inPoint=t0;ly.outPoint=t1;ly.motionBlur=true;
 if(b[3]=="split"){
  var sc=1080/s0.width*100,h=s0.height*sc/100,ph=Math.min(h,760);
  T(ly).property("ADBE Scale").setValue([sc,sc]);var py=T(ly).property("ADBE Position");
  py.setValueAtTime(t0,[540,-h/2]);py.setValueAtTime(t0+0.28,[540,ph-h/2]);py.setValueAtTime(t1-0.2,[540,ph-h/2]);py.setValueAtTime(t1,[540,-h/2]);ez(py);
  var bar=c.layers.addSolid(GOLD,"BROLL "+(k+1)+" barra",1080,10,1,c.duration);bar.moveBefore(ly);bar.inPoint=t0;bar.outPoint=t1;
  var by=T(bar).property("ADBE Position");by.setValueAtTime(t0,[540,-10]);by.setValueAtTime(t0+0.28,[540,ph+5]);by.setValueAtTime(t1-0.2,[540,ph+5]);by.setValueAtTime(t1,[540,-10]);ez(by);
  // a pessoa desce: ajuste com Transform logo acima do vídeo
  var sp=c.layers.addSolid(INK,"SPLIT "+t0,1080,1920,1,c.duration);sp.adjustmentLayer=true;sp.moveBefore(vid);sp.inPoint=t0;sp.outPoint=t1;
  var tf=sp.property("ADBE Effect Parade").addProperty("ADBE Geometry2");var dy=(b[4]!=null)?b[4]:Math.max(0,ph-230); /* split: b[4] = quanto a pessoa desce */var tp=tf.property("ADBE Geometry2-0002");
  tp.setValueAtTime(t0,[540,960]);tp.setValueAtTime(t0+0.28,[540,960+dy]);tp.setValueAtTime(t1-0.2,[540,960+dy]);tp.setValueAtTime(t1,[540,960]);ez(tp);
  blink(ly,t0,t1);
 } else if(b[3]=="full"){
  var sc=1920/s0.height*100,kb=b[7]||1.12;var w=s0.width*sc/100;if(w<1080)sc=1080/s0.width*100;
  var px=T(ly).property("ADBE Position"),fs=T(ly).property("ADBE Scale"),rz=T(ly).property("ADBE Rotate Z");
  function POS(xs,sct){var hy=s0.height*sct/100,hx=s0.width*sct/100;var x=540+(s0.width/2-xs)*sct/100,y=960+(s0.height/2-(b[6]||s0.height/2))*sct/100;
    x=Math.min(hx/2,Math.max(1080-hx/2,x));y=Math.min(hy/2,Math.max(1920-hy/2,y));return [x,y];}
  var s1=sc*kb,s2=sc*kb*1.0;var big=sc*kb*1.15;
  fs.setValueAtTime(t0,[s1*1.12,s1*1.12]);fs.setValueAtTime(t1,[sc*1.04,sc*1.04]);
  px.setValueAtTime(t0,POS(b[4],s1*1.12));px.setValueAtTime(t1,POS(b[5],sc*1.04));
  rz.setValueAtTime(t0,(k%2?2.5:-2.5));rz.setValueAtTime(t1,0);
  if(b[8]=="zoom"){fs.setValueAtTime(t0,[s1*1.6,s1*1.6]);fs.setValueAtTime(t0+0.18,[s1*1.12,s1*1.12]);}
  else if(b[8]=="slide"){var e=POS(b[4],s1*1.12);px.setValueAtTime(t0,[e[0]+1400,e[1]]);px.setValueAtTime(t0+0.2,e);}
  else if(b[8]=="whip"){var e2=POS(b[4],s1*1.12);px.setValueAtTime(t0,[e2[0]-1400,e2[1]]);px.setValueAtTime(t0+0.16,e2);}
  if(b[9]){var bc=ly.property("ADBE Effect Parade").addProperty("ADBE Brightness & Contrast 2");bc.property("ADBE Brightness & Contrast 2-0001").setValue(b[9]);}
  blink(ly,t0,t1);
 }
 L.push(ly.name+" "+b[0]+" "+t0+"-"+t1+" "+b[3]);}
// GANCHO: objeto PNG transparente sobe por baixo do título e sai voando como transição (H=null para não usar)
var H=__HOOK__;
if(H){var fa=src(H.file);var top=null;for(var j=1;j<=c.numLayers;j++){if(c.layer(j).name=="GANCHO linha 1"){top=c.layer(j);break;}}
var o1=H.out,o0=H.out-0.35,hy=H.y||1600;
var lg=c.layers.add(fa);lg.name="OBJETO gancho "+H.file;if(top)lg.moveAfter(top);lg.inPoint=0;lg.outPoint=o1;lg.motionBlur=true;var ls=(H.width||460)/fa.width*100;
var gl=lg.property("ADBE Effect Parade").addProperty("ADBE Drop Shadow");gl.property("ADBE Drop Shadow-0002").setValue(230);gl.property("ADBE Drop Shadow-0004").setValue(0);gl.property("ADBE Drop Shadow-0005").setValue(40);
var lp=T(lg).property("ADBE Position");lp.setValueAtTime(0.15,[540,2300]);lp.setValueAtTime(0.5,[540,hy]);lp.setValueAtTime(o0,[560,hy-10]);lp.setValueAtTime(o1,[1700,700]);
var lsz=T(lg).property("ADBE Scale");lsz.setValueAtTime(0.15,[ls*0.6,ls*0.6]);lsz.setValueAtTime(0.42,[ls*1.08,ls*1.08]);lsz.setValueAtTime(0.55,[ls,ls]);lsz.setValueAtTime(o0,[ls*1.06,ls*1.06]);lsz.setValueAtTime(o1,[ls*1.6,ls*1.6]);
var lr=T(lg).property("ADBE Rotate Z");lr.setValueAtTime(0.15,-10);lr.setValueAtTime(0.55,0);lr.setValueAtTime(o0,2);lr.setValueAtTime(o1,25);
L.push("gancho "+H.file+" ok");}
P.save();var f=new File("__LOG__");f.encoding="UTF-8";f.open("w");f.write(L.join("\n"));f.close();})();
