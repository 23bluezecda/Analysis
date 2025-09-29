#!/usr/bin/env python3

#####################################
### THIS SCRIPT IS DEPRECIATED, YOU SHOULD NOT NEED IT ANYMORE!!!
#####################################


import subprocess
import os
import glob
#from scipy.misc import face
import png #pip install pypng
import sys
from utils import printWarn

from BuildSpeakerPortraitDatabase import loadStoryFigureSettingData
from typing_extensions import Dict
		

basePath = os.path.join(os.getcwd(),"../pic") #Normally "figure" but I renamed it
if len(sys.argv) >= 2:
	basePath = os.path.abspath(sys.argv[1])
#print(basePath)

if __name__ == "__main__":
	if not os.path.isdir(basePath):
		print("Path specified in script doesn't exist, did you forget to supply a path as a launch argumnet?")
		sys.exit(1)
	storyFigueSettingData = loadStoryFigureSettingData()
	for ID,p in storyFigueSettingData.items():
		if ID==1406: #Bad ID, has wrong values
			continue
		#if ID!=1772:
		#	continue

		#if not "kiana" in p.pic.lower():
		#	continue
		fileName = os.path.join(basePath,p.ImagePath.lower()+".png")
		#print(fileName)
		if not os.path.isfile(fileName):
			#print("Ignoring nonexistent portrait "+fileName)
			continue
		print("Found file "+fileName)
		variants = glob.glob(os.path.join(basePath,p.ImagePath.lower())+"_*.png")
		#print(variants)
		if p.FacePosition.x == 0 and p.FacePosition.y==0:
			#print("Ignoring invalid positions, probably unused figure: "+p.pic)
			continue
		
		r=png.Reader(filename=fileName)
		data = r.read()
		p.ImageSize=data[0]

		for v in variants:
			fNameNoPath = os.path.split(v)[-1]
			fullPath = os.path.join(basePath,v)
			if '_001' in v: #Ignore 001, it's the same as 000. Let's delete it to save space too.
				os.remove(fullPath)
				continue
			r=png.Reader(filename=fullPath)
			data = r.read()

			if data[0]==p.ImageSize:
				#print("Ignoring already resized image for "+fullPath)
				continue
			elif data[0] > 512:
				printWarn("Warning: Face image size seems incorrect")
				printWarn(fullPath)
			elif p.ImageSize < 2048 and data[0] > 256:
				printWarn("Warning: Face size is too big for image, ignoring")
				printWarn(fullPath)
				continue



			facePos = p.getNormalizedFacePosition(p.ImageSize,data[0])
			#No fucking idea how these ones work but I think it may have something to do with the xpos float being .48 instead of .5
			if ID == 30233:
				facePos = (464,80)
			elif ID == 30234:
				facePos = (448,69)
			
			cmd = ["convert","-background","none",fileName,"-page","+"+str(facePos[0])+"+"+str(facePos[1]),fullPath,"-flatten",fullPath]
			print(" ".join(cmd))
			subprocess.call(cmd)
		#p = 
		#print(p.pic)
		#
