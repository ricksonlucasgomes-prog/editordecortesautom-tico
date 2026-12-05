"""ouvir.py a:b ... -> transcreve cada trecho do episódio (frases, sem max_len) para conferir emendas"""
import sys,subprocess,json,os,re
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
sys.path.insert(0,'D:/Kit Cortes/scripts'); import ep
E=ep.load()
for k,r in enumerate(sys.argv[1:]):
    a,b=map(float,r.split(':'))
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(a),'-t',str(b-a),'-i',E['src'],*ep.faixa_audio(E),'-vn','-ac','1','-ar','16000','-af','apad=pad_dur=1.5',f'o{k}.wav'],check=True)
    m=E['whisperModel'].replace(':', chr(92)+':'); env=dict(os.environ,MSYS2_ARG_CONV_EXCL='*')
    if os.path.exists(f'o{k}.srt'): os.remove(f'o{k}.srt')
    subprocess.run(['ffmpeg','-v','error','-i',f'o{k}.wav','-af',f"whisper=model='{m}':language=pt:queue=3:destination=o{k}.srt:format=srt",'-f','null','-'],check=True,env=env)
    txt=open(f'o{k}.srt',encoding='utf-8',errors='ignore').read()
    segs=re.findall(r'(\d\d):(\d\d):(\d\d)[,.](\d+) --> .*?\n(.*?)\n',txt)
    print(f'== {a}-{b}:', ' | '.join(f'{a+int(h)*3600+int(mi)*60+int(s)+int(ms)/1000:.1f} {t}' for h,mi,s,ms,t in segs))
    os.remove(f'o{k}.wav'); os.remove(f'o{k}.srt')
