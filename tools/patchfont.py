import sys
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
dst=TTFont(sys.argv[1]); donor=TTFont(sys.argv[2]); out=sys.argv[3]
chars=sys.argv[4]
s=dst['head'].unitsPerEm/donor['head'].unitsPerEm
dcm=donor.getBestCmap(); gs=donor.getGlyphSet()
cm=dst.getBestCmap()
# match vertical scale: compare cap height of 'И' when available
order=dst.getGlyphOrder()
added=[]
for ch in chars:
    cp=ord(ch)
    if cp in cm: continue
    gname=dcm[cp]
    pen=TTGlyphPen(None)
    rp=DecomposingRecordingPen(gs); gs[gname].draw(rp)
    rp.replay(TransformPen(pen,(s,0,0,s,0,0)))
    g=pen.glyph()
    newname=f'uni{cp:04X}'
    dst['glyf'][newname]=g

    adv=round(donor['hmtx'][gname][0]*s)
    g.recalcBounds(dst['glyf'])
    dst['hmtx'][newname]=(adv,getattr(g,'xMin',0))
    if 'vmtx' in dst: dst['vmtx'][newname]=(dst['head'].unitsPerEm, 0)
    for t in dst['cmap'].tables:
        if t.isUnicode() and (t.format in (4,12)) and (t.format==12 or cp<0x10000):
            t.cmap[cp]=newname
    added.append(ch)
order=dst["glyf"].glyphOrder; dst.setGlyphOrder(order)
dst['maxp'].numGlyphs=len(order)
dst.save(out)
print('added',''.join(added))
