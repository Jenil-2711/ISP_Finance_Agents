import sherpa_onnx,soundfile as sf,sys,glob
from scipy.signal import resample_poly
d=glob.glob('tts/sherpa*/')[0]
r=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=d+'base.en-encoder.int8.onnx',decoder=d+'base.en-decoder.int8.onnx',tokens=d+'base.en-tokens.txt',num_threads=4)
for f in sys.argv[1:]:
    a,sr=sf.read(f);a=a if a.ndim==1 else a.mean(1)
    st=r.create_stream();st.accept_waveform(16000,resample_poly(a,16000//100,sr//100).astype('float32'));r.decode_stream(st);print(f.split('/')[-1],st.result.text)
