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
    def count(path,kind):
        try:
            if path.is_file() and not path.is_symlink():
                sizes[kind]+=path.stat().st_size
                counts[kind]+=1
        except OSError:pass
    for key,item in entries:count(images.root/(key+'.png'),'gif' if item.get('animation') else 'image')
    for key,item in clips:count(video.root/(key+item['ext']),'video')
    # Measure the plugin directory only. FPP's other media shares the volume.
    total=0
    for directory,_,files in os.walk(data,followlinks=False):
        for name in files:
            try:total+=os.stat(os.path.join(directory,name),follow_symlinks=False).st_size
            except OSError:pass
    return dict(info,path=str(data),sizes=sizes,counts=counts,pluginBytes=total)


def page(images,video,request):
    term=str(request.get('query',''))[:100].casefold()
    category=request.get('kind','all')
    sort=request.get('sort','name')
    offset=request.get('offset',0)
    if type(offset)!=int or offset<0:raise ValueError('Invalid media page.')
    items=[]
    if category in ('all','image','gif'):
        with images.lock:entries=list(images.index.items())
        for ident,im in entries:
            kind='gif' if im.get('animation') else 'image'
            if category not in ('all',kind) or term not in im['name'].casefold():continue
            path=images.root/(ident+'.png')
            try:
                if not path.is_file() or path.is_symlink():continue
                size=path.stat().st_size
            except OSError:continue
            items.append(dict(im,id=ident,kind=kind,size=size))
    if category in ('all','video'):
        items.extend(dict(v,kind='video') for v in video.files(all_files=True) if term in v['name'].casefold())
    items.sort(key=lambda entry:entry['name'].casefold())
    if sort=='size':items.sort(key=lambda entry:-entry['size'])
    if sort=='kind':items.sort(key=lambda entry:entry['kind'])
    return dict(items=items[offset:offset+18],total=len(items),offset=offset)
