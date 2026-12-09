"""Keep a real failed collection episode before its temporary PNGs are deleted.

Hard links preserve the existing frame files on the same filesystem without copying
image data or changing recorder behavior. A complete 2425-frame Toy Blocks episode
is required in both cameras before a failure preview is exported.
"""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_FRAMES = 2425
CAMERAS = ('front', 'wrist')


def export_video(folder, output):
    command = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-n']
    for camera in CAMERAS:
        command += ['-threads', '2', '-framerate', '60', '-i', str(folder/camera/'frame-%06d.png')]
    command += ['-filter_complex_threads','1','-filter_complex',
                '[0:v]fps=30[a];[1:v]fps=30[b];[a][b]hstack=inputs=2[v]', '-map','[v]',
                '-c:v','libx264','-threads','2','-preset','fast','-crf','22',
                '-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    subprocess.run(command, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_dir', type=Path)
    parser.add_argument('--out_dir', type=Path, required=True)
    parser.add_argument('--timeout', type=int, default=3600)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=False)
    manifest = json.loads((args.run_dir/'manifest.json').read_text())
    workers = {w['worker']:w for w in manifest['workers']}
    captures = {}
    start = time.monotonic()
    connection = sqlite3.connect(f'file:{(args.run_dir/"coverage.db").resolve()}?mode=ro', uri=True, timeout=10)
    try:
        while time.monotonic()-start < args.timeout:
            if shutil.disk_usage(args.out_dir).free < 40*2**30:
                raise RuntimeError('Low disk space; capture stopped')
            rows = connection.execute('SELECT id,worker,status,reason,positions,updated FROM episodes WHERE id IN (SELECT max(id) FROM episodes GROUP BY worker)').fetchall()
            for eid,worker,status,reason,positions,updated in rows:
                if worker not in workers or status != 'reserved' or eid in captures:
                    continue
                folder = args.out_dir/f'episode_{eid}'
                for camera in CAMERAS:
                    (folder/camera).mkdir(parents=True, exist_ok=True)
                captures[eid] = dict(worker=worker, started=updated, folder=folder, linked={c:set() for c in CAMERAS}, positions=json.loads(positions))
                print(f'Watching real episode {eid} on {worker}', flush=True)
            for eid, cap in list(captures.items()):
                status, reason = connection.execute('SELECT status,reason FROM episodes WHERE id=?',(eid,)).fetchone()
                for camera in CAMERAS:
                    source = ROOT/'datasets'/workers[cap['worker']]['dataset']/'images'/f'observation.images.{camera}'/'episode-1000000'
                    for frame in source.glob('frame-*.png'):
                        if frame.name in cap['linked'][camera]:
                            continue
                        try:
                            st=frame.stat()
                            # Ignore files from the next episode if this one is already complete.
                            if st.st_mtime < cap['started'] - .01:
                                continue
                            # After the next reservation, source directory belongs to a new episode.
                            newer = next((r[0] for r in rows if r[1]==cap['worker']), eid)
                            if newer != eid:
                                break
                            os.link(frame, cap['folder']/camera/frame.name)
                            cap['linked'][camera].add(frame.name)
                        except FileNotFoundError:
                            pass  # recorder removed the source between listing and linking
                        except FileExistsError:
                            cap['linked'][camera].add(frame.name)
                if status == 'failed':
                    expected={f'frame-{i:06d}.png' for i in range(EXPECTED_FRAMES)}
                    complete=all(cap['linked'][c] == expected for c in CAMERAS)
                    print(f'Actual failure {eid}: {reason}; frames {[len(cap["linked"][c]) for c in CAMERAS]} complete={complete}',flush=True)
                    if complete:
                        output=args.out_dir/f'actual_failure_episode_{eid}.mp4'
                        export_video(cap['folder'],output)
                        metadata=dict(episode_id=eid,worker=cap['worker'],dataset=workers[cap['worker']]['dataset'],
                            positions=cap['positions'],reason=reason.replace(',storage_box',''),
                            source='Actual ongoing collection, not a replay',frames_per_camera=EXPECTED_FRAMES,
                            captured_at=datetime.now().astimezone().isoformat(),video=str(output))
                        (args.out_dir/'result.json').write_text(json.dumps(metadata,indent=2))
                        print(json.dumps(metadata),flush=True)
                        return
                    # Do not present a partial recording as a complete failure episode.
                    shutil.rmtree(cap['folder'])
                    del captures[eid]
                elif status in ('saved','abandoned'):
                    shutil.rmtree(cap['folder'])
                    del captures[eid]
            time.sleep(.08)
        raise TimeoutError('No complete failed episode captured within timeout')
    finally:
        connection.close()
        # Remove only this tool's temporary hard links; original data is untouched.
        for cap in captures.values():
            shutil.rmtree(cap['folder'],ignore_errors=True)


if __name__=='__main__':
    main()
