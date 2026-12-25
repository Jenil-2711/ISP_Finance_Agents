"""Adds the Running Cost section to the A3 infographic: moves the existing content up to make room, then lays the new section over it.

1. Edit running-cost.html, open it in Chromium and print it to running-cost.pdf (background graphics on, page size from the CSS).
2. Take the infographic as it was before the section:  git show 7dc0417:presentation/final_infographic.pdf > before.pdf
3. python3 build.py before.pdf running-cost.pdf final_infographic.pdf        (needs: pip install pikepdf)
"""
import pikepdf,sys
from pikepdf import Matrix,Operator,parse_content_stream,unparse_content_stream
SRC,SECTION,OUT=sys.argv[1:4]
H=1641; S=1587/H; seen=[]
pdf=pikepdf.open(SRC); page=pdf.pages[0]
def pxmap(x0,y0,x1,y1):
    """px box -> (scale,tx,ty) in px, None = leave"""
    if y1-y0>900: return None
    x,y=(x0+x1)/2,(y0+y1)/2
    k,ax,ay=1,0,0
    if y<420: d=0
    elif y<426: d=-8
    elif y<680: d=-12
    elif y<686: d=-20
    elif y<934: d=-22
    elif y<941: d=-24
    elif y<1310:
        d=-24
        if x<560 and y>985: k=.8; ax=306*(1-k); ay=993*(1-k)
    elif y<1318: d=-96
    elif y<1460: d=-98
    elif y<1470: d=-107
    else: d=54
    return (k*S, S*ax+561.5*(1-S), S*(ay+d))
P2D=Matrix(.75,0,0,-.75,0,1191.12)   # px -> pdf pts
def dev(m):  # px map -> device matrix
    k,tx,ty=m; return P2D.inverse()@Matrix(k,0,0,k,tx,ty)@P2D
def pt(M,x,y):
    x,y=float(x),float(y); return (M.a*x+M.c*y+M.e, M.b*x+M.d*y+M.f)
def rewrite(obj,base,form=False):
    out=[];ctm=base;stack=[];open_=[None,None]   # current wrap map, inverse op
    def close():
        if open_[0] is not None:
            out.append(([*open_[1].as_array()],Operator('cm'))); open_[0]=None
    def wrap(m):
        if m==open_[0]: return
        close()
        if m is None: return
        L=ctm@dev(m)@ctm.inverse()
        out.append(([*L.as_array()],Operator('cm'))); open_[0]=m; open_[1]=L.inverse()
    def pick(pts,ribbon=False):
        q=[pt(P2D.inverse(),*p) for p in pts]
        if ribbon: return None
        xs=[a for a,_ in q];ys=[b for _,b in q]
        return pxmap(min(xs),min(ys),max(xs),max(ys))
    path=[];pts=[];bt=None;ribbon=False
    for ins in parse_content_stream(obj):
        a=list(ins.operands);o=str(ins.operator);it=(a,ins.operator)
        if bt is not None:
            bt.append(it)
            if o=='Tm' : 
                p=pt(ctm,a[4],a[5]); tp.append(p)
            elif o in('Td','TD') and not tp: tp.append(pt(ctm,a[0],a[1]))
            if o=='ET':
                m=pick(tp[:1],ribbon) if tp else None
                if len({pick([p],ribbon) for p in tp})>1: print('MIXED TEXT',tp)
                wrap(m); out.extend(bt); bt=None
            continue
        if o=='BT': bt=[it];tp=[];continue
        if o in('m','l','c','v','y','h','re','W','W*'):
            path.append(it)
            if o=='re':
                x,y,w,h=map(float,a); pts+= [pt(ctm,x+i*w,y+j*h) for i in(0,1) for j in(0,1)]
            else: pts+=[pt(ctm,a[i],a[i+1]) for i in range(0,len(a),2)]
            continue
        if o in('n','f','F','f*','S','s','B','B*','b','b*'):
            wrap(pick(pts,ribbon)); out.extend(path); out.append(it); path=[];pts=[];continue
        if o=='Do':
            x=res(obj).XObject[a[0]]
            n=str(a[0])
            if n.startswith('/fz') or n=='/fullpage':
                close(); fm=Matrix(x.get('/Matrix',pikepdf.Array([1,0,0,1,0,0])))
                rewrite(x,fm@ctm,True)
            else:
                b=[float(v) for v in x.BBox]; wrap(pick([pt(ctm,b[0],b[1]),pt(ctm,b[2],b[3])]))
            out.append(it);continue
        if o=='q': close();stack.append((ctm,ribbon))
        elif o=='Q': close();ctm,ribbon=stack.pop()
        elif o=='cm':
            close();M=Matrix(*[float(v) for v in a]);ctm=M@ctm
            if abs(M.b)>1 and abs(M.a)>1: ribbon=True
        elif o in('sh',): print('SHADING',ctm)
        out.append(it)
    close()
    data=unparse_content_stream(out)
    if form: obj.write(data)
    else: page.obj.Contents=pdf.make_stream(data)
def res(o): return o.Resources if not isinstance(o,pikepdf.Page) else o.obj.Resources
rewrite(page,Matrix())
g=pikepdf.open(SECTION)
page.add_overlay(g.pages[0],pikepdf.Rectangle(841.92*(1-S)/2,0,841.92*(1+S)/2,1191.12))
pdf.save(OUT,compress_streams=True)
