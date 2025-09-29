#!/usr/bin/env python3
import sys
import json
import os
from typing import Dict,List,Any
from enum import Enum
from utils import load_textmap
from utils import TEXTMAP_COLUMNS as COLUMNS
from json import JSONEncoder

def _default(self, obj):
    return getattr(obj.__class__, "to_json", _default.default)(obj)

_default.default = JSONEncoder().default
JSONEncoder.default = _default

textMap = load_textmap()

class LDType(Enum):
	CHARACTER = 1
	BOSS = 2
	ENEMY = 3
	UNKNOWN = 4

#ID	Icon	Type	DrawingID	DevX	DevY	AvatarID	Scale	AvatarOffX	AvatarOffY	Charaname	Age	Birth	Des	Skill	Voice	Voicename	EliteID	EliteName	EliteDes	IsUnlock
class LibraryData():
	def __init__(self,info):
		self.charID:int = int(info[0])
		self.icon:int = int(info[1])
		self.type:LDType = LDType(int(info[2]))
		self.drawingID:str = info[3]
		#we don't care about 4,5,6,7,8,9
		self.name:List[str] = [info[10]]+textMap[int(info[10])]
		self.age:List[str] = textMap[int(info[11])]
		self.birthday:List[str] = textMap[int(info[12])]
		self.description:List[str] = textMap[int(info[13])]
		self.skill:List[str] = textMap[int(info[14])]
		#voice lines info[15]
		#voice names info[16]
		#Everything else is useless

	def to_json(self) -> dict:
		#Need to copy or d['type'] will overwrite the reference to d.type somehow
		d = vars(self).copy()
		d['type'] = d['type'].value
		return d



libraryDatas:List[LibraryData] = []
with open(os.path.join("GameData","LibraryData.tsv")) as f:
	f.readline() # skip first four lines, I don't know why they're here
	f.readline()
	f.readline()
	f.readline()
	while True:
		line = f.readline()
		if not line:
			break
		info=line.split('\t')
		if info[2]=="4": #It's a different struct, dunno why it's here
			continue
		libraryDatas.append(LibraryData(info))


print(libraryDatas[0].to_json())
with open("LibraryData.json",'w',encoding='utf-8') as f:
	f.write(json.dumps(libraryDatas,indent=4,ensure_ascii=False))

txt = ""
for d in libraryDatas:
	txt+= f"<h3 title='{d.name}'>{textMap[d.name][COLUMNS.ENGLISH]}</h3>"
	txt+="<h4>"+" / ".join(textMap[d.name][:COLUMNS.PORTUGUESE])+"</h4>"
	txt+="<p><b>Age:</b> "+" / ".join(d.age)
	txt+="</p><p><b>Birthday:</b> "+" <b>/</b> ".join(d.birthday)
	txt+="</p><p><b>Skill:</b></p>"
	for i in range(len(d.skill)):
		l=d.skill[i]
		if l:
			txt+="<p><b>"+COLUMNS.toShortLang(i)+" </b>"+l.replace("#n","<br>")+"</p>"
	txt+="</p><p><b>Description:</b></p> "
	for i in range(len(d.description)):
		l=d.description[i]
		if l:
			txt+="<p><b>"+COLUMNS.toShortLang(i)+" </b>"+l.replace("#n","<br>")+"</p>"
	txt+="<p>"+d.drawingID+"</p><p>"+str(d.charID)+"</p>"
	txt+="<br><br>"

with open("LibraryData.html", 'w') as f:
	f.write(txt)

dictionary:List[dict] = []
with open(os.path.join("GameData","LibraryKeyWordData.tsv")) as f:
	f.readline() # skip first four lines, I don't know why they're here
	f.readline()
	f.readline()
	f.readline()
	while True:
		line = f.readline()
		if not line:
			break
		info=line.split('\t')
		dictionary.append({
			"name":textMap[int(info[1])],
			"desc":textMap[int(info[2])]
		})

txt = ""
for definition in dictionary:
	txt+="<h3>"+definition['name'][COLUMNS.ENGLISH]+"</h3>"
	txt+="<h4>"+" / ".join(definition['name'])+"</h4>"
	for l in definition['desc']:
		txt+="<p>"+l.replace("#n","<br>")+"</p>"
with open("LibraryDictionary.html",'w') as f:
	f.write(txt)
