/* The widget list and its shortcuts contain only local preferences. */
(() => {
  'use strict';
  // Shared drawing settings are separate from feature defaults. Build fresh
  // arrays per layer so edits to favorites, palettes or actions stay isolated.
  const leagueLists=()=>({nfl:[],ncaaf:[],nba:[],nhl:[],mlb:[]});
  const features={
    clock:()=>({style:'digital',hour24:false,seconds:false,clockShowDate:false,clockShowWeather:false,
      clockShowAmPm:false,clockLeadingZero:false,clockDateFormat:'%a %b %d'}),
    date:()=>({format:'MM/DD'}),
    weekday:()=>({weekdayMode:'current',weekdayFormat:'long'}),
    weekdays:()=>({weekdayMode:'all',weekdayFormat:'short'}),
    countdown:()=>({format:'days',target:'',doneText:'00:00:00',trigger:false,sequence:'',actionType:'sequence',busyPolicy:'skip',
      countdownPreset:'custom',countdownStyle:'card',countdownDays:'calendar',countdownTitle:'COUNTDOWN',
      countdownIconMode:'event',countdownIcon:'',countdownLabelFont:'pixel',repeatYearly:false}),
    tune:()=>({label:'TUNE TO',station:'89.3',band:'FM',tuneLayout:'stacked'}),
    text:()=>({text:'YOUR TEXT',textSizing:'native'}),
    ticker:()=>({text:'WELCOME TO FINCH LANDING · TUNE TO 89.3 FM',source:'custom',leagues:['nfl'],teams:leagueLists(),
      includeLive:false,sportsLogos:true,sportsNames:'name',selectedGames:leagueLists(),speed:10,direction:'left',gap:24}),
    scoreboard:()=>({scoreboardLeague:'nfl',scoreboardTeam:'',scoreboardGame:'',scoreboardLogos:true,scoreboardNames:'abbr',
      scoreboardDetails:true,scoreboardCard:'next',scoreboardLayout:'adaptive',scoreboardInfo:'auto',scoreboardWaitingTitle:'NEXT GAME',
      scoreboardWaitingText:'Schedule not announced',scoreboardTeamLabel:'',celebrationEnabled:true,celebrationWin:true,
      celebrationTeam:'both',celebrationStyle:'sport',celebrationArea:'center',celebrationSeconds:7,celebrationWinSeconds:10,
      celebrationFont:'pixel',celebrationFontSize:0,celebrationColor:'#ffffff',celebrationSpeed:20,celebrationPalette:[],
      scoreboardActions:false,scoreboardStreaming:false,scoreboardDelay:0,scoreboardActionTeam:'follow',
      scoreboardBusyPolicy:'skip',scoreActions:{}}),
    image:()=>({image:'',fit:'contain',opacity:100}),
    video:()=>({videoSource:'file',videoFile:'',videoUrl:'',videoLoop:true,videoLive:false,videoStart:0,fit:'contain'}),
    marquee:()=>({speed:8,marqueeStyle:'chase',palette:['#ff3b4e','#ffe55c','#42a5ff'],bulbSize:2,bulbGap:1,thickness:1}),
    birthday:()=>({birthdayGreeting:'HAPPY BIRTHDAY',birthdayPerson:'',birthdayDays:0,birthdayAge:true,birthdayEmpty:''}),
    shape:()=>({shape:'star',shapeFilled:true,shapeThickness:1})
  };
  function defaults(type){
    return {
      font:['clock','countdown'].includes(type)?'seven':'pixel',fontSize:0,color:type==='scoreboard'?'#ffffff':'#42a5ff',
      accent:'#ffcf4a',dimColor:'#17283d',background:'',align:'center',text:'',locked:false,
      textMetrics:'natural',effectFit:'clip',fontRendering:'crisp',textSizing:'fit',textDepth:0,depthColor:'#6b1820',
      depthDirection:'downright',textMotion:'none',motionPeriod:3,motionAmount:3,motionSpeed:10,motionGap:24,
      inTransition:'none',outTransition:'none',inSeconds:1,outSeconds:1,startDelay:0,displaySeconds:0,transitionEase:'smooth',
      textEffect:'none',outlineColor:'#000000',outlineSize:1,shadowColor:'#000000',shadowX:1,shadowY:1,textStyles:{},textTemplate:'',
      cropLeft:0,cropRight:0,cropTop:0,cropBottom:0,blendMode:'normal',layerOpacity:100,layerBrightness:100,layerContrast:0,
      layerHue:0,layerSaturation:100,layerScale:100,layerScaleEnd:100,layerRotate:0,layerRotateEnd:0,
      layerX:0,layerY:0,layerXEnd:0,layerYEnd:0,layerSeconds:5,layerAnimate:false,layerLoop:true,
      colorPalette:[],paletteMode:'original',chromaKey:false,chromaColor:'#000000',chromaTolerance:0,...features[type]?.()
    };
  }
  // Old files may contain all feature keys on a single text layer. Import
  // review recognizes them without adding them to new widgets.
  const knownFields=()=>Object.assign(defaults('text'),...Object.values(features).map(create=>create()));
  const groups={
    'Text and signs':['text','ticker','tune'],
    'Clocks and events':['clock','date','weekday','weekdays','countdown','birthday'],
    'Media and sports':['image','video','scoreboard'],
    Weather:['temperature','weather','icon','humidity','wind'],
    'Shapes and borders':['shape','line','rectangle','marquee']
  };
  const examples={
    text:['Aa','Write a message or use live values'],ticker:['⇠','Scroll text or a sports feed'],
    tune:['FM','Show a radio station and frequency'],clock:['◷','Digital, styled or analog time'],
    date:['31','Show the current date'],weekday:['Fr','Display today’s weekday'],
    weekdays:['▥','Highlight today in the week'],countdown:['⌛','Count down to a holiday or date'],
    birthday:['♧','Show names from the birthday calendar'],image:['▧','Show a still picture or animated GIF'],
    video:['▶','Play a file or stream'],scoreboard:['VS','Follow a team or one specific game'],
    temperature:['°','Display the outdoor temperature'],weather:['☁','Show local conditions'],
    icon:['☀','Draw current weather'],humidity:['%','Show relative humidity'],wind:['≋','Display wind speed'],
    shape:['★','Add a geometric shape'],line:['━','Divide areas of the panel'],
    rectangle:['□','Frame a region'],marquee:['▤','Animate a border']
  };
  function icon(element,kind){
    const mark=element('span','tc-widget-symbol',examples[kind]?.[0]||'');
    mark.setAttribute('aria-hidden','true');return mark;
  }
  function start({$,element,labels,add,preview,allowed}){
    const palette=$('palette'),search=$('widget-search'),sample=$('widget-example');
    function read(name){
      try{const data=JSON.parse(localStorage.getItem('tc-widget-'+name));if(Array.isArray(data))return data.filter(k=>typeof k==='string'&&Object.hasOwn(labels,k));}catch(_){}
      return [];
    }
    function write(name,values){try{localStorage.setItem('tc-widget-'+name,JSON.stringify(values));}catch(_){}}
    let favorites=read('favorites'),recent=read('recent');
    const folders=new Map();
    function row(kind,shortcut){
      const line=element('div','tc-choice'),b=element('button','btn btn-outline-secondary',labels[kind]);
      b.type='button';b.draggable=true;b.dataset[shortcut?'shortcut':'type']=kind;
      b.prepend(icon(element,kind));b.title=examples[kind][1]+' · Click or drag onto the panel';
      b.onclick=()=>add(kind);b.ondragstart=e=>e.dataTransfer.setData('text/plain',kind);
      b.onfocus=b.onmouseenter=()=>{if($('widget-samples').checked)preview(kind,sample);};
      b.disabled=!allowed(kind);line.append(b);
      if(!shortcut){
        const star=element('button','btn btn-sm tc-favorite',favorites.includes(kind)?'★':'☆');
        const label='Favorite '+labels[kind];
        star.type='button';star.title=label;star.setAttribute('aria-label',label);
        star.setAttribute('aria-pressed',String(favorites.includes(kind)));
        star.onclick=()=>{
          favorites=favorites.includes(kind)?favorites.filter(k=>k!==kind):[kind,...favorites];
          write('favorites',favorites);star.textContent=favorites.includes(kind)?'★':'☆';
          star.setAttribute('aria-pressed',String(favorites.includes(kind)));shortcuts();
        };
        line.append(star);
      }
      line.dataset.search=[kind,labels[kind],examples[kind][1]].join(' ').toLowerCase();return line;
    }
    function group(name,items,shortcut=false){
      const box=element('details','tc-picker-group'),heading=element('summary','small fw-semibold',name);
      box.open=true;box.append(heading);
      for(const k of items)box.append(row(k,shortcut));
      palette.append(box);folders.set(name,box);return box;
    }
    function shortcuts(){
      for(const [heading,items] of [['Favorites',favorites],['Recent',recent.filter(k=>!favorites.includes(k))]]){
        const box=folders.get(heading);
        box.replaceChildren(box.firstChild,...items.map(k=>row(k,true)));
        box.hidden=items.length===0||!!search.value.trim();
      }
    }
    group('Favorites',[]);group('Recent',[]);shortcuts();
    for(const [name,types] of Object.entries(groups))group(name,types);
    search.oninput=()=>{
      const q=search.value.trim().toLowerCase();shortcuts();
      for(const name of Object.keys(groups)){
        const box=folders.get(name);
        for(const line of box.querySelectorAll('.tc-choice'))line.hidden=!(line.dataset.search+' '+name.toLowerCase()).includes(q);
        box.hidden=!box.querySelector('.tc-choice:not([hidden])');
        if(q&&!box.hidden)box.open=true;
      }
    };
    $('widget-samples').onchange=()=>{sample.hidden=true;};
    return {
      recent(kind){recent=[kind,...recent.filter(k=>k!==kind)].slice(0,3);write('recent',recent);shortcuts();},
      refresh(){for(const btn of palette.querySelectorAll('[data-type],[data-shortcut]'))btn.disabled=!allowed(btn.dataset.type||btn.dataset.shortcut);}
    };
  }
  window.TurtleWidgetLibrary={start,icon,defaults,knownFields};
})();
