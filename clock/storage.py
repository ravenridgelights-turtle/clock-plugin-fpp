"""Space checks share the filesystem used by the actual write. No network or disk scan on a frame."""
import os
import shutil

MIB=1024*1024
DEFAULT_RESERVE=128


def capacity(path,reserve=DEFAULT_RESERVE):
    try:
        total,used,free=shutil.disk_usage(path)
    except OSError as exc:
        raise ValueError('Cannot check available FPP storage. Check the media mount.') from exc
    return dict(total=total,used=used,free=free,reserve=reserve*MIB,
                available=max(0,free-reserve*MIB),low=free<=(reserve+32)*MIB)


def require_space(path,amount,reserve=DEFAULT_RESERVE):
    disk=capacity(path,reserve)
    if disk['free']<amount+disk['reserve']:
        raise ValueError(f"Insufficient storage on {path}. Need {(amount+MIB-1)//MIB} MiB plus {reserve} MiB free for FPP. Only {disk['free']//MIB} MiB free.")


def check_staging(staging,root,amount,reserve):
    if os.stat(staging).st_dev==os.stat(root).st_dev:
        require_space(root,amount+2*MIB,reserve)
    else:
        require_space(staging,amount,4)
        require_space(root,2*MIB,reserve)


def report(images,video):
    data=images.root.parent
    info=capacity(images.root,images.reserve)
    sizes=dict(image=0,gif=0,video=0)
    counts=dict.fromkeys(sizes,0)
    with images.lock:entries=list(images.index.items())
    with video.lock:clips=list(video.index.items())
    missing=[]
    def count(path,kind,item):
        try:
            if path.is_file() and not path.is_symlink():
                sizes[kind]+=path.stat().st_size
                counts[kind]+=1
                return
        except OSError:pass
        if len(missing)<24:missing.append(item.get('name',path.name))
    for key,item in entries:count(images.root/(key+'.png'),'gif' if item.get('animation') else 'image',item)
    for key,item in clips:count(video.root/(key+item['ext']),'video',item)
    # Measure the plugin directory only. FPP's other media shares the volume.
    total=thumbs=cache=fonts=0
    for directory,_,files in os.walk(data,followlinks=False):
        relative=os.path.relpath(directory,data).split(os.sep)[0]
        for name in files:
            try:size=os.stat(os.path.join(directory,name),follow_symlinks=False).st_size
            except OSError:continue
            total+=size
            if name.endswith('.thumb.png'):thumbs+=size
            elif relative in ('team-logos','cache') or name in ('sports.json','weather.json'):cache+=size
            elif name.lower().endswith(('.ttf','.otf','.ttc','.woff','.woff2')):fonts+=size
    def mount(path):
        path=path.resolve()
        while path.parent!=path and not os.path.ismount(path):path=path.parent
        return str(path)
    present=sum(counts.values())
    extra={}
    if video.media!=video.root and video.media.is_dir():
        try:
            extra=dict(capacity(video.media,0),path=str(video.media),mount=mount(video.media))
        except (OSError,ValueError):pass
    return dict(info,path=str(data),sizes=sizes,counts=counts,pluginBytes=total,mediaCount=present,
                missingCount=len(entries)+len(clips)-present,missing=missing,mount=mount(images.root),
                thumbnailBytes=thumbs,cacheBytes=cache,fontBytes=fonts,fppVideos=extra)


def edit_item(images,video,request):
    """Only change display metadata in the existing, private plugin indexes."""
    import re
    from .config import atomic_json
    ident=request.get('id')
    if not isinstance(ident,str) or not re.fullmatch('[a-f0-9]{32}',ident):raise ValueError('Choose an uploaded file.')
    kind=request.get('kind')
    if kind not in ('video','image','gif'):raise ValueError('Choose a media type.')
    store=video if kind=='video' else images
    changes={}
    for name,limit in [('name',80),('folder',40)]:
        if name not in request:continue
        value=request[name]
        if not isinstance(value,str) or len(value)>limit or re.search(r'[\x00-\x1f/\\]',value) or value.strip() in ('.','..'):
            raise ValueError(f'Use a short {name} without slashes or control characters.')
        if name=='name' and not value.strip():raise ValueError('Enter a display name.')
        changes[name]=value.strip()
    if 'favorite' in request:
        if type(request['favorite'])!=bool:raise ValueError('Invalid favorite setting.')
        changes['favorite']=request['favorite']
    if not changes:raise ValueError('Choose a change to save.')
    with store.lock:
        if ident not in store.index:raise ValueError('File is no longer in the library.')
        updated=dict(store.index)
        entry=dict(updated[ident],**changes)
        updated[ident]=entry
        path=store.root/'index.json'
        require_space(store.root,(path.stat().st_size if path.exists() else 0)+16384,store.reserve)
        atomic_json(path,updated)
        store.index=updated
        return dict(id=ident,**{key:entry.get(key) for key in ('name','folder','favorite')})


def page(images,video,request):
    term=str(request.get('query',''))[:100].casefold()
    category=request.get('kind','all')
    sort=request.get('sort','name')
    offset=request.get('offset',0)
    if type(offset)!=int or offset<0:raise ValueError('Invalid media page.')
    folder=request.get('folder','')
    recent=request.get('recent',[])
    if not isinstance(recent,list) or len(recent)>48 or any(not isinstance(k,str) or len(k)>300 for k in recent):
        raise ValueError('Invalid recent media list.')
    priority={key:i for i,key in enumerate(recent)}
    items=[]
    if category in ('all','image','gif'):
        with images.lock:entries=list(images.index.items())
        for ident,im in entries:
            kind='gif' if im.get('animation') else 'image'
            if category not in ('all',kind) or term not in im['name'].casefold():continue
            path=images.root/(ident+'.png')
            try:
                if not path.is_file() or path.is_symlink():continue
                stat=path.stat()
            except OSError:continue
            items.append(dict(im,id=ident,kind=kind,size=stat.st_size,modified=int(stat.st_mtime)))
    if category in ('all','video'):
        items.extend(dict(v,kind='video') for v in video.files(all_files=True) if term in v['name'].casefold())
    with images.lock:folders={entry.get('folder') for entry in images.index.values()}
    with video.lock:folders.update(entry.get('folder') for entry in video.index.values())
    if folder=='favorites':items=[item for item in items if item.get('favorite')]
    elif folder=='recent':items=[item for item in items if item['id'] in priority]
    elif folder=='unfiled':items=[item for item in items if not item.get('folder')]
    elif isinstance(folder,str) and folder.startswith('folder:'):
        items=[item for item in items if item.get('folder')==folder[7:]]
    items.sort(key=lambda entry:entry['name'].casefold())
    if sort=='date':items.sort(key=lambda entry:-entry.get('modified',0))
    if folder=='recent':items.sort(key=lambda entry:priority[entry['id']])
    if sort=='size':items.sort(key=lambda entry:-entry['size'])
    if sort=='kind':items.sort(key=lambda entry:entry['kind'])
    visible=items[offset:offset+18]
    for item in visible:
        if item['kind']!='video':item['thumbnail']=(images.root/(item['id']+'.thumb.png')).is_file()
    return dict(items=visible,total=len(items),offset=offset,folders=sorted(filter(None,folders),key=str.casefold))
