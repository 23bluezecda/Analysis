#!/usr/bin/env python3
from convertToInterpreter import KyusyoMissionDataStruct, StoryChoiceData
from typing_extensions import List, Dict

kyusyoMissionDatas:List[KyusyoMissionDataStruct] = []
with open("GameData/KyusyoMissionData.tsv",'r') as f:
	f.readline()
	f.readline()
	f.readline()
	f.readline()
	while True:
		l = f.readline()
		if not l.strip():
			break
		kyusyoMissionDatas.append(KyusyoMissionDataStruct(l))

KyusyoChoicePartsList:Dict[int,StoryChoiceData] = {}
with open("GameData/KyusyoStoryChoiceData.tsv",'r') as f:
	f.readline()
	f.readline()
	f.readline()
	f.readline()
	while True:
		l = f.readline()
		if not l.strip():
			break
		t=l.split("\t")
		KyusyoChoicePartsList[int(t[0])]=StoryChoiceData(t)

KyusyoStoryPartsList = []
for mission in kyusyoMissionDatas:
	KyusyoStoryPartsList.append(mission.StoryIDStart)
KyusyoStoryPartsList.sort()

def getNextClosestEndPart(start:int)->int:
	if start==0:
		return 17 #Because it will skip the first index... Yeah it's dumb
	for n in KyusyoStoryPartsList:
		if start > n or start==n:
			#print(str(start)+" < "+str(n))
			continue
		else:
			#print("Closest to "+str(start)+" is "+str(n))
			return n
	#print("No end, returning final part")
	return 1429

