"""KiCad の S 式を読む・書く小さな道具（記号のライブラリからピンを取り出す）"""
import re
TOK = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')
def parse(text):
    stack=[[]]
    for m in TOK.finditer(text):
        t=m.group(0)
        if t=='(':
            stack.append([])
        elif t==')':
            x=stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t)
    return stack[0]
def unq(s): return s[1:-1].replace('\\"','"') if isinstance(s,str) and s.startswith('"') else s
def find(node, key): return [c for c in node if isinstance(c,list) and c and c[0]==key]
def dump(n, ind=0):
    if not isinstance(n,list): return n
    if all(not isinstance(c,list) for c in n): return '('+' '.join(n)+')'
    pad='\t'*(ind+1)
    return '('+' '.join(c for c in n if not isinstance(c,list)) + ''.join('\n'+pad+dump(c,ind+1) for c in n if isinstance(c,list))+'\n'+'\t'*ind+')'
LIBDIR='/usr/share/kicad/symbols/'
_cache={}
def libsym(libid):
    lib,name=libid.split(':')
    if lib not in _cache:
        _cache[lib]=parse(open(LIBDIR+lib+'.kicad_sym',encoding='utf-8').read())[0]
    for s in find(_cache[lib],'symbol'):
        if unq(s[1])==name:
            ext=find(s,'extends')
            if ext: raise ValueError(f'{libid} extends {ext}')
            return s
    raise KeyError(libid)
def pins(sym):
    out=[]
    for sub in find(sym,'symbol'):
        nm=unq(sub[1]); unit=int(nm.split('_')[-2])
        for p in find(sub,'pin'):
            at=find(p,'at')[0]; num=unq(find(p,'number')[0][1]); name=unq(find(p,'name')[0][1])
            out.append(dict(num=num,name=name,type=p[1],x=float(at[1]),y=float(at[2]),ang=float(at[3]),unit=unit))
    return out
