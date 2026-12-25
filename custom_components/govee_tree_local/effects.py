"""Local scene encoding and animations for H60B2."""
import base64
import colorsys
import functools
import math
import operator
import re

from .catalog import SCENES

HEADS = ("Oben", "Mitte", "Unten")
IDLE = "Kein Effekt"

def packet(prefix):
    body = bytes(prefix).ljust(19, b"\0")
    encoded = base64.b64encode(body + bytes([functools.reduce(operator.xor, body)]))
    return {"command": [encoded.decode()]}


def level(value):
    return min(255, max(0, int(value)))


EFFECTS = ("Wandernder Regenbogen", "Kaminfeuer", "Meereswellen", "Polarlicht",
           "Lauflicht lokal", "Weihnachten", "Sternschnuppen", "Farbverlauf lokal")
DEFAULT = "#FF5800,#6722FF"
PERIOD = .20


def mix(a, b, ratio):
    return tuple(round(x+(y-x)*ratio) for x,y in zip(a,b))


def palette(text):
    if not re.fullmatch(r"#[\dA-Fa-f]{6},#[\dA-Fa-f]{6}",text,re.ASCII):
        raise ValueError("Zwei RGB-Farben im Format #FF5800,#6722FF erwartet")
    return [tuple(bytes.fromhex(c[1:])) for c in text.split(",")]


def pixel(effect, step, band, colors):
    """Three heads from top to bottom. Brightness stays under master control."""
    wave = (1 + math.cos(2*math.pi*(band/3-step/10)))/2
    if effect == EFFECTS[0]:
        return tuple(round(c*255) for c in colorsys.hsv_to_rgb((band/3-step/20)%1, .97, 1))
    if effect == EFFECTS[1]:
        flicker = (.5+.28*math.sin(2.1*step+band)+.22*math.sin(1.7*band-1.6*step))
        return mix((100,9,0),(255,109,9),flicker)
    if effect == EFFECTS[2]:
        return mix((0,8,75),(0,217,248),wave)
    if effect == EFFECTS[3]:
        return mix((84,0,166),(6,240,143),.7*wave+.15*(1+math.sin(step*.31+band)))
    if effect == EFFECTS[4]:
        return (255,144,35) if band==step%3 else (8,2,0)
    if effect == EFFECTS[5]:
        return ((200,0,3),(0,105,14),(255,165,47))[(band+step//2)%3]
    if effect == EFFECTS[6]:
        return ((222,242,255),(65,112,208),(19,30,96))[(step-band)%3]
    if effect == EFFECTS[7]:
        return mix(*colors, (1-math.cos(math.pi*(band/2-step/12)))/2)
    raise ValueError(effect)


SPEEDS = {"Langsam": 3, "Normal": 2, "Schnell": 1}


def scene(code,b):
 data=base64.b64decode(b,validate=True)
 frames=[]
 if data:
  parts=[data[:14]]+[data[j:j+17] for j in range(14,len(data),17)]
  if len(parts)<2: raise ValueError("Invalid scene data")
  for i,chunk in enumerate(parts):
   pre=[163,0,1,len(parts),2] if not i else [163,255 if i==len(parts)-1 else i]
   frames.extend(packet(pre+list(chunk))['command'])
 frames.extend(packet([51,5,4,code%256,code//256])['command'])
 return {'command':frames}

ALL_EFFECTS = [IDLE, *sorted(SCENES), *EFFECTS]
