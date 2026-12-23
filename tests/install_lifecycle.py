"""Isolated CI install/start/reinstall/uninstall with a real systemd manager.

Run as root on the disposable GitHub runner, never on an FPP player. Only a
new fixture tree is populated; the plugin's own unit/hooks run as on FPP.
"""
import json
import base64
import io
from PIL import Image
import os
import shlex
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(args, **kw):
    kw.setdefault('check', True)
    kw.setdefault('text', True)
    return subprocess.run(args, **kw)


def rpc(request):
    # FPP's Apache account is fpp. Test the real group/socket permissions too.
    code = '''import json,socket,sys
with socket.socket(socket.AF_UNIX) as s:
 s.settimeout(4)
 s.connect('/run/clock-plugin-fpp/control.sock')
 s.sendall(sys.argv[1].encode()+b'\\n')
 response=json.loads(s.makefile('rb').readline())
 assert response['ok'],response
 print(json.dumps(response['data']))
'''
    result = run(['runuser', '-u', 'fpp', '--', '/usr/bin/python3', '-c', code, json.dumps(request)], capture_output=True)
    return json.loads(result.stdout)


def ready():
    deadline = time.monotonic()+12
    last = None
    while time.monotonic() < deadline:
        try:
            run(['systemctl', 'is-active', '--quiet', 'clock-plugin-fpp.service'], capture_output=True)
            return rpc(dict(action='get'))
        except Exception as e:
            last = e
            time.sleep(.2)
    run(['systemctl', 'status', '--no-pager', 'clock-plugin-fpp.service'], check=False)
    raise RuntimeError('Installed clock service did not become ready') from last


def main():
    if os.geteuid() != 0:
        raise SystemExit('This disposable-runner lifecycle test requires root.')
    if subprocess.run(['id', '-u', 'fpp'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        run(['useradd', '--system', '--user-group', '--home-dir', '/home/fpp', '--create-home', 'fpp'])
    # PrivateTmp=true in the production service: keep its fixture outside /tmp.
    with tempfile.TemporaryDirectory(prefix='turtle-clock-install-', dir='/var/lib') as tmp:
        fixture = Path(tmp)
        fixture.chmod(0o755)
        media = fixture/'media'
        plugin = media/'plugins/clock-plugin-fpp'
        plugin.mkdir(parents=True)
        archive = subprocess.Popen(['git', 'archive', 'HEAD'], cwd=ROOT, stdout=subprocess.PIPE)
        run(['tar', '-x', '-C', str(plugin)], stdin=archive.stdout)
        archive.stdout.close()
        if archive.wait() != 0:
            raise RuntimeError('Could not prepare tracked plugin files.')
        scripts = fixture/'core/scripts'
        scripts.mkdir(parents=True)
        (scripts/'common').write_text('MEDIADIR='+shlex.quote(str(media))+'\nLOGDIR="${MEDIADIR}/logs"\n')
        # Emulate only the supported CSP helper, not Apache's global settings.
        # The real service lifecycle continues to use systemd.
        policy_helper = scripts/'ManageApacheContentPolicy.sh'
        policy_helper.write_text("""#!/bin/bash
. "$(dirname "$0")/common"
exec /usr/bin/python3 - "$MEDIADIR/config/csp_allowed_domains.json" "$@" <<'PYCODE'
import json, sys
from pathlib import Path
path, action, directive, origin = sys.argv[1:]
p=Path(path)
d=json.loads(p.read_text())
values=d.setdefault(directive, [])
if action=='add' and origin not in values:
    values.append(origin)
elif action=='remove' and origin in values:
    values.remove(origin)
p.write_text(json.dumps(d))
PYCODE
""")
        policy_helper.chmod(0o755)
        policy = media/'config/csp_allowed_domains.json'
        policy.parent.mkdir(parents=True, exist_ok=True)
        original_policy = {'connect-src': ['https://example.invalid'], 'img-src': ['blob:']}
        policy.write_text(json.dumps(original_policy))
        origin = 'https://tile.openstreetmap.org'
        marker = media/'plugindata/clock-plugin-fpp/map-csp-added'
        def policy_values():
            return json.loads(policy.read_text())
        env = dict(os.environ, FPPDIR=str(scripts.parent))
        sentinels = {'sequences/keep.fseq': b'original sequence fixture',
                     'config/channeloutputs.json': b'{"original-panels":true}',
                     'config/co-other.json': b'{"original-other":true}',
                     'config/co-bbbStrings.json': b'{"original-strings":true}'}
        for relative, data in sentinels.items():
            path = media/relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        def hook(name, **extra):
            run(['bash', str(plugin/'scripts'/name)], env=dict(env, **extra))
        def intact():
            for relative, data in sentinels.items():
                assert (media/relative).read_bytes() == data, relative+' changed'
        try:
            hook('fpp_install.sh')
            initial = ready()
            assert marker.exists() and origin in policy_values()['connect-src']
            assert not initial['config']['enabled']
            assert initial['status']['state'] == 'stopped'
            stream = io.BytesIO()
            Image.new('RGB', (2,2), '#32ab77').save(stream, 'PNG')
            uploaded = rpc(dict(action='upload_image', data=base64.b64encode(stream.getvalue()).decode(), name='Keep background'))
            initial['config']['backgroundImage'] = uploaded['id']
            stream=io.BytesIO()
            Image.new('RGB',(8,8),'red').save(stream,'GIF',save_all=True,append_images=[Image.new('RGB',(8,8),'blue')],duration=500,loop=0)
            gif=rpc(dict(action='upload_image',data=base64.b64encode(stream.getvalue()).decode(),name='Keep fireworks.gif'))
            initial['config']['widgets'].append(dict(id='keep_gif',type='image',x=0,y=0,w=8,h=8,image=gif['id']))
            rpc(dict(action='save', config=initial['config']))
            intact()
            hook('preStop.sh')
            assert subprocess.run(['systemctl', 'is-active', '--quiet', 'clock-plugin-fpp.service']).returncode != 0
            hook('postStart.sh')
            ready()
            hook('fpp_install.sh')  # idempotent update
            ready()
            hook('fpp_uninstall.sh', FPP_PLUGIN_REINSTALL='1')
            assert (media/'plugindata/clock-plugin-fpp/layout.json').exists()
            assert marker.exists() and origin in policy_values()['connect-src']
            intact()
            hook('fpp_install.sh')
            restored = ready()
            assert not restored['config']['enabled']
            assert restored['config']['backgroundImage'] == uploaded['id']
            assert restored['images'][0]['id'] == uploaded['id']
            assert next(im for im in restored['images'] if im['id']==gif['id'])['animation']['frames']==2
            assert next(w for w in restored['config']['widgets'] if w['id']=='keep_gif')['image']==gif['id']
            hook('fpp_uninstall.sh')
            assert not (media/'plugindata/clock-plugin-fpp').exists()
            assert not Path('/etc/systemd/system/clock-plugin-fpp.service').exists()
            intact()
            assert policy_values() == original_policy
            hook('fpp_uninstall.sh')  # removal is idempotent
            # An allowance made by another plugin/admin must survive.
            shared_policy = dict(original_policy, **{'connect-src': original_policy['connect-src']+[origin]})
            policy.write_text(json.dumps(shared_policy))
            hook('fpp_install.sh')
            ready()
            assert not marker.exists()
            hook('fpp_uninstall.sh')
            assert policy_values() == shared_policy
            print('PASS: real systemd install/start/hooks/reinstall/uninstall; local images, core sequences and output settings preserved.')
        finally:
            hook('fpp_uninstall.sh')


if __name__ == '__main__':
    main()
