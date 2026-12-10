/* Turtle Clock browser preview. No frame uploads, video, WebGL or animation loop. */
(() => {
  'use strict';
  const API='plugin.php?plugin=clock-plugin-fpp&nopage=1&';
  const segments={a:[[2,0],[7,0],[8,1],[7,2],[2,2],[1,1]],b:[[8,2],[9,3],[9,7],[8,8],[7,7],[7,3]],c:[[8,9],[9,10],[9,14],[8,15],[7,14],[7,10]],d:[[2,15],[7,15],[8,16],[7,17],[2,17],[1,16]],e:[[1,9],[2,10],[2,14],[1,15],[0,14],[0,10]],f:[[1,2],[2,3],[2,7],[1,8],[0,7],[0,3]],g:[[2,7],[7,7],[8,8],[7,9],[2,9],[1,8]]};
  const digits=Object.fromEntries(['abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg'].map((v,i)=>[String(i),v]));
  const surface=(w,h)=>{const c=document.createElement('canvas');c.width=Math.max(1,w);c.height=Math.max(1,h);return c;};
  const ctx=c=>{const x=c.getContext('2d');x.imageSmoothingEnabled=false;return x;};
  const pad=n=>String(n).padStart(2,'0');
  let glyphs;
  let ready;
  const fontLoads=new Map();
  async function loadFonts(config){
    await Promise.all([...new Set(config.widgets.map(w=>w.font))].filter(n=>['sans','mono','serif'].includes(n)).map(name=>{
      if(!fontLoads.has(name))fontLoads.set(name,(async()=>{const font=new FontFace('TC-'+name,'url("'+API+'page=font.php&font='+name+'")');await font.load();document.fonts.add(font);})());
      return fontLoads.get(name);
    }));
  }
  async function load(){
    if(ready)return ready;
    ready=(async()=>{
      const r=await fetch(API+'file=assets/glyphs.json');if(!r.ok)throw new Error('Could not load pixel fonts.');glyphs=await r.json();
    })();return ready;
  }
  function parts(timestamp,tz){
    const f=new Intl.DateTimeFormat('en-US',{timeZone:tz,year:'numeric',month:'2-digit',day:'2-digit',weekday:'long',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
    const p=Object.fromEntries(f.formatToParts(new Date(timestamp)).map(a=>[a.type,a.value]));
    for(const k of ['year','month','day','hour','minute','second'])p[k]=Number(p[k]);return p;
  }
  function targetMillis(value,tz){
    if(!value)return NaN;
    if(/Z$|[+-]\d\d:\d\d$/.test(value))return Date.parse(value);
    const m=value.match(/^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d)(?::(\d\d))?$/);if(!m)return NaN;
    const desired=Date.UTC(+m[1],+m[2]-1,+m[3],+m[4],+m[5],+(m[6]||0));let guess=desired;
    for(let i=0;i<3;i++){const p=parts(guess,tz);const actual=Date.UTC(p.year,p.month-1,p.day,p.hour,p.minute,p.second);guess+=desired-actual;}
    return guess;
  }
  function condition(code,day=true){
    if(code===0)return ['CLEAR',day?'sun':'moon'];
    if([1,2].includes(code))return ['PARTLY CLOUDY','partly'];if(code===3)return ['CLOUDY','cloud'];
    if([45,48].includes(code))return ['FOG','fog'];if([71,73,75,77,85,86].includes(code))return ['SNOW','snow'];
    if([95,96,99].includes(code))return ['STORM','storm'];if([51,53,55,56,57,61,63,65,66,67,80,81,82].includes(code))return ['RAIN','rain'];
    return ['UNKNOWN','unknown'];
  }
  function value(w,key,suffix=''){return (w[key]==null?'--':Math.round(w[key]))+suffix;}
  function text(w,p,weather,now,tz){
    switch(w.type){
      case 'clock':return (w.hour24?pad(p.hour):String(p.hour%12||12))+':'+pad(p.minute)+(w.seconds?':'+pad(p.second):'');
      case 'date':return w.format==='DD/MM'?pad(p.day)+'/'+pad(p.month):w.format==='YYYY-MM-DD'?p.year+'-'+pad(p.month)+'-'+pad(p.day):w.format==='MON DD'?['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'][p.month-1]+' '+pad(p.day):pad(p.month)+'/'+pad(p.day);
      case 'weekday':return p.weekday.toUpperCase();
      case 'temperature':return value(weather,'temp','°'+(weather.units==='celsius'?'C':'F'));
      case 'humidity':return value(weather,'humidity','%');
      case 'wind':return value(weather,'wind',weather.units==='celsius'?'KPH':'MPH');
      case 'weather':return weather.code==null?'NO WEATHER':condition(weather.code,weather.isDay)[0];
      case 'countdown':{
        const target=targetMillis(w.target,tz);if(!Number.isFinite(target))return 'SET DATE';
        let s=Math.max(0,Math.ceil((target-now)/1000));if(!s)return w.doneText||'00:00:00';
        const d=Math.floor(s/86400);s%=86400;const h=Math.floor(s/3600);s%=3600;const m=Math.floor(s/60);s%=60;
        if(w.format==='days')return d+'D';if(w.format==='hms')return pad(d*24+h)+':'+pad(m)+':'+pad(s);
        if(w.format==='compact')return d?d+'D '+pad(h)+'H':pad(h)+':'+pad(m)+':'+pad(s);
        return d+'D '+pad(h)+':'+pad(m)+':'+pad(s);
      }
      case 'text':{
        const tokens={time:text({type:'clock'},p,weather,now,tz),date:pad(p.month)+'/'+pad(p.day)+'/'+p.year,weekday:p.weekday,temp:text({type:'temperature'},p,weather,now,tz),humidity:value(weather,'humidity','%'),wind:text({type:'wind'},p,weather,now,tz),weather:text({type:'weather'},p,weather,now,tz),ampm:p.hour<12?'AM':'PM'};
        return (w.text||'').replace(/\{(\w+)\}/g,(all,k)=>tokens[k.toLowerCase()]??all);
      }
      default:return '';
    }
  }
  function bitmap(text,font,color,dark){
    if(font==='seven'){
      const widths=Array.from(text,ch=>':.'.includes(ch)?4:ch===' '?6:10);const c=surface(widths.reduce((a,b)=>a+b,0)+text.length-1,18),d=ctx(c);let x=0;
      Array.from(text).forEach((ch,i)=>{
        if(digits[ch]||ch==='-'){
          const active=digits[ch]||'g';for(const [key,points] of Object.entries(segments)){
            d.fillStyle=active.includes(key)?color:dark;d.beginPath();points.forEach(([a,b],j)=>j?d.lineTo(x+a,b):d.moveTo(x+a,b));d.closePath();d.fill();
          }
        }else if(':.'.includes(ch)){
          d.fillStyle=color;for(const y of ch===':'?[5,12]:[15])d.fillRect(x+1,y,2,2);
        }else if(ch!==' '){d.drawImage(bitmap(ch,'pixel',color,dark),x,2,widths[i],14);}
        x+=widths[i]+1;
      });return c;
    }
    text=text.toUpperCase();const set=glyphs[font==='compact'?'compact':'pixel'],h=font==='compact'?5:7,mag=font==='dots'?3:1,bold=font==='bold'?1:0;
    const chars=Array.from(text,ch=>set[ch]||set['?']);const width=chars.reduce((n,rows)=>n+rows[0].length,0)+Math.max(0,text.length-1)+bold;
    const c=surface(width*mag,h*mag),d=ctx(c);d.fillStyle=color;let x=0;
    for(const rows of chars){rows.forEach((row,y)=>Array.from(row).forEach((bit,i)=>{if(bit!=='1')return;if(font==='dots'){d.beginPath();d.ellipse((x+i)*3+.5,y*3+.5,1,1,0,0,Math.PI*2);d.fill();}else d.fillRect(x+i,y,1+bold,1);}));x+=rows[0].length+1;}return c;
  }
  function paintText(c,t,w){
    const font=w.font||'pixel';let base;
    if(['sans','mono','serif'].includes(font)){
      const size=Math.min(256,w.fontSize||c.height),tmp=ctx(surface(1,1));tmp.font=size+'px "TC-'+font+'"';
      const m=tmp.measureText(t),top=Math.ceil(m.actualBoundingBoxAscent||size*.8),bottom=Math.ceil(m.actualBoundingBoxDescent||0);
      base=surface(Math.ceil(m.width),top+bottom);const b=ctx(base);b.font=tmp.font;b.fillStyle=w.color;b.textBaseline='alphabetic';b.fillText(t,0,top);
    }else base=bitmap(t,font,w.color,w.dimColor||'#17283d');
    let scale=Math.min(c.width/base.width,c.height/base.height);if(w.fontSize)scale=Math.min(scale,w.fontSize/base.height);
    if(!['sans','mono','serif','seven'].includes(font)&&scale>=1)scale=Math.max(1,Math.floor(scale));
    const bw=Math.max(1,Math.floor(base.width*scale)),bh=Math.max(1,Math.floor(base.height*scale));
    const x=w.align==='left'?0:w.align==='right'?c.width-bw:Math.floor((c.width-bw)/2);
    ctx(c).drawImage(base,x,Math.floor((c.height-bh)/2),bw,bh);
  }
  function icon(c,w,weather){
    const name=condition(weather.code,weather.isDay)[1],base=surface(16,16),d=ctx(base);
    function ellipse(x,y,ww,hh,color){d.fillStyle=color;d.beginPath();d.ellipse(x+ww/2,y+hh/2,ww/2,hh/2,0,0,Math.PI*2);d.fill();}
    if(['sun','partly'].includes(name)){
      ellipse(5,2,7,7,w.accent);d.fillStyle=w.accent;for(const [x,y] of [[8,0],[8,10],[3,5],[13,5],[3,0],[12,0],[3,9],[12,9]])d.fillRect(x,y,1,1);
    }
    if(name==='moon'){ellipse(3,1,11,12,w.accent);d.globalCompositeOperation='destination-out';ellipse(7,0,9,10,w.color);d.globalCompositeOperation='source-over';}
    if(['partly','cloud','rain','snow','storm','fog'].includes(name)){
      ellipse(1,6,8,7,w.color);ellipse(5,4,8,9,w.color);ellipse(9,7,7,6,w.color);d.fillStyle=w.color;d.fillRect(4,9,9,4);
    }
    d.fillStyle=w.accent;if(['rain','snow'].includes(name))for(const x of [3,8,13]){d.fillRect(x,14,1,1);d.fillRect(x-1,15,1,1);}
    if(name==='fog')d.fillRect(2,14,12,1);
    if(name==='storm'){d.beginPath();[[8,10],[5,14],[8,14],[6,15],[11,12],[8,12]].forEach(([x,y],i)=>i?d.lineTo(x,y):d.moveTo(x,y));d.fill();}
    if(name==='unknown')paintText(base,'?',{...w,font:'pixel',fontSize:0});
    const size=Math.max(1,Math.floor(Math.min(c.width,c.height)));ctx(c).drawImage(base,Math.floor((c.width-size)/2),Math.floor((c.height-size)/2),size,size);
  }
  function draw(canvas,config,timestamp,weather,timezone){
    if(!glyphs)return;
    const p=parts(timestamp,timezone);canvas.width=config.width;canvas.height=config.height;const d=ctx(canvas);d.fillStyle=config.background;d.fillRect(0,0,canvas.width,canvas.height);
    for(const w of config.widgets){
      const c=surface(w.w,w.h),b=ctx(c);if(w.background){b.fillStyle=w.background;b.fillRect(0,0,c.width,c.height);}
      if(w.type==='weekdays'){
        const active=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'].indexOf(p.weekday);
        ['MON','TUE','WED','THU','FRI','SAT','SUN'].forEach((t,i)=>{const y=Math.floor(i*c.height/7),row=surface(c.width,Math.max(1,Math.floor((i+1)*c.height/7)-y-1));paintText(row,t,{...w,color:i===active?w.color:w.dimColor});b.drawImage(row,0,y);});
      }else if(w.type==='icon')icon(c,w,weather);
      else if(w.type==='line'){b.fillStyle=w.color;b.fillRect(0,0,c.width,c.height);}
      else if(w.type==='rectangle'){b.strokeStyle=w.color;b.strokeRect(.5,.5,c.width-1,c.height-1);}
      else if(w.type==='clock'&&w.style==='analog'){
        const cx=(c.width-1)/2,cy=(c.height-1)/2,r=Math.max(1,Math.min(cx,cy)-1);b.strokeStyle=w.dimColor;b.beginPath();b.arc(cx,cy,r,0,Math.PI*2);b.stroke();b.fillStyle=w.color;
        for(let i=0;i<12;i++)b.fillRect(Math.round(cx+Math.sin(i*Math.PI/6)*(r-1)),Math.round(cy-Math.cos(i*Math.PI/6)*(r-1)),1,1);
        const hands=[[p.hour%12+p.minute/60,r*.53,w.color],[p.minute/5+p.second/300,r*.8,w.color]];if(w.seconds)hands.push([p.second/5,r*.9,w.accent]);
        hands.forEach(([v,len,color])=>{b.strokeStyle=color;b.beginPath();b.moveTo(cx,cy);b.lineTo(Math.round(cx+Math.sin(v*Math.PI/6)*len),Math.round(cy-Math.cos(v*Math.PI/6)*len));b.stroke();});
      }else if(w.type==='clock'&&w.style==='flip'){
        const ts=text(w,p,weather,timestamp,timezone).split(':'),cw=Math.max(1,Math.floor((c.width-(ts.length-1)*2)/ts.length));
        ts.forEach((t,i)=>{const card=surface(cw,c.height),cc=ctx(card);cc.fillStyle=w.dimColor;cc.fillRect(0,0,cw,c.height);paintText(card,t,w);cc.fillStyle=w.background||config.background;cc.fillRect(0,Math.floor(c.height/2),cw,1);b.drawImage(card,i*(cw+2),0);});
      }else paintText(c,text(w,p,weather,timestamp,timezone),w);
      d.drawImage(c,w.x,w.y);
    }
    if(config.brightness<100){d.fillStyle='rgba(0,0,0,'+(1-config.brightness/100)+')';d.fillRect(0,0,canvas.width,canvas.height);}
  }
  window.TurtleRenderer={load,loadFonts,draw,parts,targetMillis,text};
})();
