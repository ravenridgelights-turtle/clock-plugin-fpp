"""User-selected FPP peers and native command payloads; no network scanning."""
import re
from .config import choice,field_number


def host(value):
    value=str(value or '').strip()
    if value and (len(value)>253 or not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?(?::[0-9]{1,5})?',value)):
        raise ValueError('Use an FPP IP address or hostname, optionally with a port.')
    if ':' in value and not 1<=int(value.rsplit(':',1)[1])<=65535:raise ValueError('Invalid FPP port.')
    return value


def action(value):
    name=str(value.get('sequence',''))[:240]
    if name and (any(ch in name for ch in ('/','\\','\0')) or name in ('.','..')):raise ValueError('Choose a file or playlist name without a path.')
    return dict(sequence=name,actionType=choice(value.get('actionType','sequence'),('sequence','playlist','effect','fseqEffect'),'scoring command'),host=host(value.get('host','')),startChannel=field_number('startChannel',value.get('startChannel', 1),'Effect start channel'),loop=bool(value.get('loop',False)),background=bool(value.get('background',False)),ifNotRunning=bool(value.get('ifNotRunning',True)),model=str(value.get('model',''))[:200])


def payload(w):
    kind=w['actionType'];name=w['sequence'];flag=lambda key:'true' if w.get(key) else 'false'
    if kind in ('sequence','fseqEffect') and not name.lower().endswith('.fseq'):name+='.fseq'
    if kind=='effect':command='Effect Start';args=[name.removesuffix('.eseq'),str(w.get('startChannel',1)),flag('loop'),flag('background'),flag('ifNotRunning'),w.get('model','')]
    elif kind=='fseqEffect':command='FSEQ Effect Start';args=[name,flag('loop'),flag('background'),flag('ifNotRunning')]
    else:command='Start Playlist';args=[name,'false','false','false']
    return dict(command=command,args=args,multisyncCommand=False)


def client(fpp,address):
    from .fpp import FPP
    address=host(address)
    return FPP('http://'+address) if address else fpp


def catalog(fpp,address=''):
    target=client(fpp,address);result={}
    for key,path in (('sequences','/api/sequence'),('playlists','/api/playlists'),('effects','/api/effects'),('models','/api/overlays/models')):
        try:
            items=target.request(path)
            if isinstance(items,dict):items=items.get(key,[])
            if not isinstance(items,list):items=[]
            result[key]=[str(item if isinstance(item,str) else item.get('name',item.get('Name','')))[:240] for item in items[:1000]]
        except Exception as exc:result[key]=[];result.setdefault('warnings',[]).append(key+': '+str(exc)[:150])
    result['host']=host(address);return result


def peers(fpp):
    data=fpp.request('/api/fppd/multiSyncSystems');items=data.get('systems',[]) if isinstance(data,dict) else []
    result={}
    for item in items[:128]:
        address=item.get('address',item.get('IP',''))
        try:address=host(address)
        except ValueError:continue
        if address:result[address]=dict(host=address,name=str(item.get('hostname',item.get('hostName',address)))[:100])
    return list(result.values())
