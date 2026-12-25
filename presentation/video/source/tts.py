from kokoro_onnx import Kokoro;import soundfile as sf,sys,concurrent.futures as cf
k=Kokoro('tts/kokoro-v1.0.onnx','tts/voices-v1.0.bin')
L={'s1':"Every loan is more than just a number. It's a financial decision that shapes your future.",
's2a':"But understanding your loan, tracking changes, and knowing when to refinance can be complicated.",'s2b':"Meet Loan Pilot.",
's3':"Interest rates change. Financial circumstances evolve. New opportunities appear. But knowing which decision actually benefits you requires more than a simple calculator.",
's4':"Loan Pilot brings together five specialised AI agents. Each has a distinct responsibility, working together to understand your loans, evaluate possibilities, coordinate financial planning, and explain the results.",
's5':"But intelligence alone isn't enough when money is involved. That's why Loan Pilot combines AI coordination with a deterministic financial engine, evidence checks, and independent number verification.",
's6':"From evaluating refinancing offers and comparing switching costs, to analysing prepayment against investment, and understanding changing interest rates, Loan Pilot helps turn complex financial scenarios into understandable decisions.",
's7':"Every recommendation needs a reason. Loan Pilot keeps evidence and explanations visible, while ensuring the final decision remains yours.",
's8a':"Because better financial decisions begin with better understanding.",'s8b':"Loan Pilot. Your loans, intelligently planned.",'s8c':"Your decisions, always in control."}
v,sp=sys.argv[1],float(sys.argv[2])
for n,t in L.items():
    a,r=k.create(t,voice=v,speed=sp,lang='en-gb' if v[0]=='b' else 'en-us');sf.write(f'tts/{v}_{n}.wav',a,r);print(v,n,round(len(a)/r,2))
