#!/usr/bin/env python3
import json as JSON
import os
import glob
import xml.etree.ElementTree as ET
import sys
import png
from typing import Dict,List,Union
import math
from utils import printWarn, load_textmap

class ResizingList(list):
	def extendListIfTooShort(self,idx):
		diff_len=idx-len(self)
		if diff_len > 0:
			self+=[None]*diff_len
	
	def __setitem__(self,i,val):
		self.extendListIfTooShort(i+1)
		super(ResizingList,self).__setitem__(i,val)


#Stolen from https://scipython.com/book2/chapter-4-the-core-python-language-ii/examples/a-2d-vector-class/
class Vector2D:
	"""A two-dimensional vector with Cartesian coordinates."""

	def __init__(self, x:float, y:float):
		self.x, self.y = x, y

	def __str__(self):
		"""Human-readable string representation of the vector."""
		return '(x: {:g}, y: {:g})'.format(self.x, self.y)

	def __repr__(self):
		"""Unambiguous string representation of the vector."""
		return repr((self.x, self.y))

	def dot(self, other: "Vector2D")-> float:
		"""The scalar (dot) product of self and other. Both must be vectors."""

		#if not isinstance(other, Vector2D):
		#	raise TypeError('Can only take dot product of two Vector2D objects')
		return self.x * other.x + self.y * other.y
	# Alias the __matmul__ method to dot so we can use a @ b as well as a.dot(b).
	__matmul__ = dot

	def __sub__(self, other):
		"""Vector subtraction."""
		return Vector2D(self.x - other.x, self.y - other.y)

	def __add__(self, other):
		"""Vector addition."""
		return Vector2D(self.x + other.x, self.y + other.y)

	def __mul__(self, scalar:Union[int,float]):
		"""Multiplication of a vector by a scalar."""

		if isinstance(scalar, int) or isinstance(scalar, float):
			return Vector2D(self.x*scalar, self.y*scalar)
		raise NotImplementedError('Can only multiply Vector2D by a scalar')

	def __rmul__(self, scalar):
		"""Reflected multiplication so vector * scalar also works."""
		return self.__mul__(scalar)

	def __neg__(self):
		"""Negation of the vector (invert through origin.)"""
		return Vector2D(-self.x, -self.y)

	def __truediv__(self, scalar):
		"""True division of the vector by a scalar."""
		return Vector2D(self.x / scalar, self.y / scalar)

	def __mod__(self, scalar):
		"""One way to implement modulus operation: for each component."""
		return Vector2D(self.x % scalar, self.y % scalar)

	def __abs__(self):
		"""Absolute value (magnitude) of the vector."""
		return math.sqrt(self.x**2 + self.y**2)

	def distance_to(self, other):
		"""The distance between vectors self and other."""
		return abs(self - other)

	def to_polar(self):
		"""Return the vector's components in polar coordinates."""
		return self.__abs__(), math.atan2(self.y, self.x)


"""
ID	PNGName	DevY	StorySide	FigueName	FacePosition	FlipOnOtherSide	Scale
0	图片路径	立绘y轴的偏移	非九霄中人物的默认站位，1为左，2为右	人物名字	脸的位置（替换）	当立绘放在storyside另一边时，是否翻转	大小
Picture path	The offset of the y-axis of the vertical picture	is not the default position of the characters in Jiuxiao, 1 is left, 2 is the right	Character name	Position of the face (replacement)	When the vertical picture is placed on the other side of the storyside, whether to flip	the size
int	string	float	int	int	List<float>	bool	float
"""
class StoryFigureSettingDataStruct():
	def __init__(self, info:list[str]):
		self.ImagePath=info[1]
		self.DevY=info[2]
		self.StorySide=float(info[4])    #What the fuck is this even for???
		self.SpeakerName=int(info[5])  #This is a TextID, pulled from textMap_en
									   #x,y coords of replacement face
		x,y = [float(h) for h in info[6].split(";")]
		self.FacePosition:Vector2D = Vector2D(x,y)
		'''Stores face position, but the y-axis is flipped and x/y is centered.
		In most cases you DO NOT want this, use getNormalizedFacePosition().
		'''

		#self.FacePosition=[round(float(h)) for h in info[6].split(";")]
		self.FlipOnOtherSide=(info[7]=="1")
		self.Scale=float(info[8])

		self.ImageSize = -1

		
	# We have no way of knowing the size without loading the image, so
	# it's a function. It probably shouldn't be, but the image needs to
	# be loaded and I don't want to load it twice.
	def getNormalizedFacePosition(self, source_image_size:int=1024, face_image_size:int=256):
		"""Calculates and returns the non-centered x and y positions of the face image.

		Args:
			source_image_size (int, optional): The main image size. Defaults to 1024.
			face_image_size (int, optional): The size of the expression images. Defaults to 256.

		Raises:
			ArithmeticError: Throws if somehow the calculated position of the expression image is so far off that it wouldn't show up.

		Returns:
			float: x position
			float: y position
		"""		
		
		#the X and Y values always assume a 1024x1024 image, so 
		#if we have an image larger than that it needs to be multiplied
		#Mihoyo also flips the Y axis (WHY DO THEY DO THIS) so we need to subtract from height
		real_offset_sizes:Vector2D = self.FacePosition*source_image_size/1024.0
		#print("position after resize:            " + str(real_offset_sizes))
		#un-flip the y-axis
		real_offset_sizes.y = source_image_size-real_offset_sizes.y
		#print("position after y-axis correction: " + str(real_offset_sizes))
		#print(f"Centering by subtracting {face_image_size/2} to both axises")
		#Now we need to un-center the offset
		real_offset_sizes = Vector2D(real_offset_sizes.x-face_image_size/2,real_offset_sizes.y-face_image_size/2)
		

		#Mihoyo used a negative y-value for ID 809 so this isn't always an error
		if real_offset_sizes.x <= 0 or real_offset_sizes.y <= 0:
			printWarn(f"Calculation result was negative for {self.ImagePath}: "+str(real_offset_sizes))
			printWarn("If your image still looks okay, you can ignore this.")
			#print(str(self))
			#print(real_offset_sizes)
			#raise ArithmeticError("Failed to calculate proper size for image "+self.ImagePath+", size "+str(source_image_size)+" face "+str(face_image_size))
		if real_offset_sizes.x < -face_image_size or real_offset_sizes.y < -face_image_size:
			raise ArithmeticError("Failed to calculate proper size for image "+self.ImagePath+", size "+str(source_image_size)+" face "+str(face_image_size))
		

		return (real_offset_sizes.x,real_offset_sizes.y)
	
	#fullPath is unbound, this will throw an error.
	# def getImageMagickCommandLine(self,source_image_size:int=1024, face_image_size:int=256, variant:int=1) -> str:
	# 	facePos = self.getNormalizedFacePosition(source_image_size, face_image_size)
	# 	fName = self.ImagePath.lower()+"_"+str(variant).zfill(3)+".png"
	# 	cmd = ["convert","-background","none",self.ImagePath,"-page","+"+str(facePos[0])+"+"+str(facePos[1]), fullPath,"-flatten",fullPath]
	# 	print(" ".join(cmd))
	# 	return " ".join(cmd)


	#def getPercentFacePosition(self, source_image_size:int=1024, face_image_size:int=256):

	def getPercentFacePositionString(self, source_image_size:int=1024, face_image_size:int=256):
		x,y = self.getNormalizedFacePosition(source_image_size, face_image_size)
		return f"width: {face_image_size/source_image_size*100.0:.4f}%; left: {x/source_image_size*100.0:.4f}%; top: {y/source_image_size*100.0:.4f}%"

	def __str__(self) -> str:
		return ', '.join("%s: %s" % item for item in vars(self).items())


def loadStoryFigureSettingData(path:str="") -> Dict[int,StoryFigureSettingDataStruct]:
	storyFigueSettingData:Dict[int,StoryFigureSettingDataStruct] = {}

	if not path:
		thisScriptDir = os.path.dirname(os.path.realpath(__file__))
		path = os.path.join(thisScriptDir,"GameData","StoryFigueSettingData.tsv")

	with open(path,'r') as f:
		f.readline() # skip first four lines, I don't know why they're here
		f.readline()
		f.readline()
		f.readline()
		while True:
			line = f.readline()
			if not line:
				break
			info=line.split('\t')
			
			storyFigueSettingData[int(info[0])]=StoryFigureSettingDataStruct(info)
	return storyFigueSettingData


def addSpeakerWithoutEmpty(arr:List[str])->List[str]:
	newList = arr.copy()
	for i in range(len(newList)):
		if newList[i]=="XXX":
			newList[i]=""
	return newList

#To make sure it's returning 100% correct results for all portraits. To be implemented eventually.
def auditNormalizedFacePosition():
	pass

if __name__=='__main__':
	print("Plz wait, loading all text!")
	textMap = load_textmap()


			
	storyFigueSettingData = loadStoryFigureSettingData()
	
	basePath = os.path.join(os.getcwd(),"../pic") #Normally "figure" but I renamed it

	speakers:Dict[int,List[str]] = { 0:["","","","",""] }
	portraits = {}

	for ID in storyFigueSettingData:
		d = storyFigueSettingData[ID]
		if d.SpeakerName in textMap:
			speakers[d.SpeakerName]=addSpeakerWithoutEmpty(textMap[d.SpeakerName])

		fileName = os.path.join(basePath,d.ImagePath.lower()+".png")
		if not os.path.isfile(fileName):
			printWarn("Ignoring nonexistent portrait "+fileName)
			continue

		r=png.Reader(filename=fileName)
		data = r.read()
		d.ImageSize=data[0]

		portraits[ID]=[d.ImagePath.lower()]
		knownImageExpressionSize = 256
		numExpressions = 0

		for i in range(1,50):
			fName = d.ImagePath.lower()+"_"+str(i).zfill(3)+".png"
			if os.path.isfile(os.path.join(basePath,fName)):
				#if len(portraits[ID]) < 2: #001 is identical to 0 so just duplicate it
				#	portraits[ID].append(portraits[ID][0])
				#print(f"[{ID:04}] found "+fName)
				numExpressions=i
				
				#I think it can be assumed that all expressions are the same size
				if i == 1:
					fullPath = os.path.join(basePath,fName)
					r=png.Reader(filename=fullPath)
					data = r.read()
					knownImageExpressionSize = data[0]
		
		if numExpressions > 0:
			print(f"[{ID:04}] found up to {numExpressions} expressions")

		if numExpressions > 0:
			calculated = d.getPercentFacePositionString(d.ImageSize,knownImageExpressionSize)
			portraits[ID]+=[numExpressions,calculated]

	with open(os.path.join("GameData","PartnerPosterData.tsv"),'r') as f:
		f.readline()
		while True:
			line = f.readline()
			if not line:
				break
			info=line.split('\t')
			textID = int(info[4])
			if textID in textMap and textID not in speakers:
				#Ignoring type check because json serializer converts int keys to str later anyways. Don't try this at home, kids!
				speakers[textID]=addSpeakerWithoutEmpty(textMap[textID]) #type: ignore
				

	musicDB = ResizingList([])
	for f in os.listdir("../audio"):
		if os.path.isfile("../audio/"+f) and "_" in f:
			#n = int(f.split("_")[1])
			n = int(f[4:7])
			musicDB[n]=f[:-4]
			
	with open('database.json','wb') as f:
		f.write(JSON.dumps({'speakers':speakers,'portraits':portraits,'music':musicDB}, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))
		print("Generated database.json")
