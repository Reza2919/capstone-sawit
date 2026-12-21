"""Compact on-image cards with collision avoidance; presentation only."""
import math
import cv2
import numpy as np

SIZE = (1920, 1080)
FONT = cv2.FONT_HERSHEY_SIMPLEX
CARD_W, CARD_H = 346, 100


def intersection(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def expanded(rect, margin=6):
    return (rect[0]-margin, rect[1]-margin, rect[2]+margin, rect[3]+margin)


class CalloutRenderer:
    def __init__(self):
        self.previous = {}
        self.last_cards = []
        self.audit = dict(frames=0, max_cards=0, card_collisions=0, clipped_cards=0)

    def place(self, entries, boxes):
        occupied, result = [], []
        for entry, box in zip(entries, boxes):
            key = ('T', entry['track_id']) if entry.get('track_id') is not None else ('P', entry.get('detection_index',0))
            x1,y1,x2,y2 = box
            candidates = [(x1,y1-CARD_H-12),(x2-CARD_W,y1-CARD_H-12),
                          (x1,y2+12),(x2-CARD_W,y2+12),
                          (x1-CARD_W-14,(y1+y2-CARD_H)/2),
                          (x2+14,(y1+y2-CARD_H)/2)]
            previous = self.previous.get(key)
            if previous:
                candidates.insert(0,previous[:2])
            candidates += [(x,y) for y in range(82, 875, 66) for x in range(20, 1560, 102)]
            best = None
            for x,y in candidates:
                x=round(max(14,min(SIZE[0]-CARD_W-14,x)))
                y=round(max(78,min(968-CARD_H,y)))
                rect=(x,y,x+CARD_W,y+CARD_H)
                if any(intersection(expanded(rect),r)>0 for r in occupied):
                    continue
                coverage=sum(intersection(rect,b) for b in boxes)/(CARD_W*CARD_H)
                distance=math.hypot((x+CARD_W/2)-(x1+x2)/2,(y+CARD_H/2)-(y1+y2)/2)
                movement=math.hypot(x-previous[0],y-previous[1]) if previous else 0
                cost=coverage*10000 + distance*.18 + min(movement,180)*.08
                if best is None or cost<best[0]:best=(cost,rect)
            if best is None:
                raise ValueError('No non-overlapping callout placement available')
            rect=best[1];occupied.append(rect);result.append(rect);self.previous[key]=rect
        return result

    def __call__(self, frame, entries, frame_index, fps, total):
        canvas=np.full((1080,1920,3),(20,27,25),np.uint8)
        h,w=frame.shape[:2];scale=min(1872/w,900/h)
        width,height=round(w*scale),round(h*scale)
        left=(1920-width)//2;top=76+(900-height)//2
        canvas[top:top+height,left:left+width]=cv2.resize(frame,(width,height))
        ordered=sorted(entries,key=lambda e:(e.get('track_id') is None,e.get('track_id') or 0,e.get('detection_index',0)))
        boxes=[tuple(round(v*scale)+(left if i%2==0 else top) for i,v in enumerate(e['outer'])) for e in ordered]
        cards=self.place(ordered,boxes);self.last_cards=cards
        self.audit['frames']+=1;self.audit['max_cards']=max(self.audit['max_cards'],len(cards))
        for i,a in enumerate(cards):
            self.audit['clipped_cards']+=int(not (0<=a[0]<a[2]<=1920 and 0<=a[1]<a[3]<=1080))
            self.audit['card_collisions']+=sum(intersection(a,b)>0 for b in cards[i+1:])
        for entry,box,card in zip(ordered,boxes,cards):
            pending=entry.get('track_id') is None
            label=f"P{entry.get('detection_index',0)+1}" if pending else f"TRK {entry['track_id']}"
            color=(230,185,75) if pending else (112,218,116) if entry['passport']!='UNKNOWN' else (65,190,245)
            cv2.rectangle(canvas,box[:2],box[2:],color,2)
            # Leaders end at the box edge rather than covering the fruit centre.
            cx,cy=(card[0]+card[2])//2,(card[1]+card[3])//2
            bx,by=max(box[0],min(box[2],cx)),max(box[1],min(box[3],cy))
            ex,ey=max(card[0],min(card[2],bx)),max(card[1],min(card[3],by))
            cv2.line(canvas,(bx,by),(ex,ey),color,1,cv2.LINE_AA)
            cv2.circle(canvas,(bx,by),3,color,-1,cv2.LINE_AA)
        for entry,card in zip(ordered,cards):
            pending=entry.get('track_id') is None
            label=f"P{entry.get('detection_index',0)+1}" if pending else f"TRK {entry['track_id']}"
            color=(230,185,75) if pending else (112,218,116) if entry['passport']!='UNKNOWN' else (65,190,245)
            identity=entry['passport'] if entry['passport']!='UNKNOWN' else 'ID belum dikenal'
            grade={'MENTAH':'Kurang masak','MATANG':'Masak','OVERRIPE':'Terlalu masak'}.get(entry['grade'],'Belum tersedia')
            x1,y1,x2,y2=card
            patch=canvas[y1:y2,x1:x2];dark=np.full_like(patch,(22,31,27));cv2.addWeighted(patch,.12,dark,.88,0,patch)
            cv2.rectangle(canvas,(x1,y1),(x2,y2),color,1)
            lines=[f'{label} | {identity}',f'Kematangan (prediksi): {grade}',f"Skor ID: {entry['score']:.3f}"+(' | PENDING' if pending else '')]
            for j,line in enumerate(lines):
                font=.62 if j==0 else .57
                tw=cv2.getTextSize(line,FONT,font,1)[0][0]
                if tw>CARD_W-20:font*=(CARD_W-20)/tw
                cv2.putText(canvas,line,(x1+10,y1+25+j*29),FONT,font,color if j==0 else (240,240,240),1,cv2.LINE_AA)
        return canvas
