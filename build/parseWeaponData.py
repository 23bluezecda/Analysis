#!/usr/bin/env python3
import os
from utils import load_textmap, RepresentsFloat, RepresentsInt, TEXTMAP_COLUMNS
from typing import List
from types import SimpleNamespace
import sys

class WeaponDataV3(SimpleNamespace):
	Name:str
	"""Do not be fooled, this is the internal name of the weapon. DisplayTitle is the TextMap ID."""
	ID:int
	Rarity:int
	Cost:int
	MaxLv:int
	ExpType:int
	SellPriceBase:int
	SellPriceAdd:int
	ExpProvideBase:int
	ExpProvideAdd:int
	BaseType:str
	Anitype:str
	BulletMod:str
	DisplayTitle:int
	"""The TextMap ID of the weapon name."""
	DisplayDescription:int
	DisplayNumber:int
	"""User-facing weapon ID, not the real one."""
	DisplayImage:int
	"""You can see the image with https://static.image.mihoyo.com/hsod2_webview/images/broadcast_top/equip_icon/png/XXX.png where XXX is DisplayImage padded to 3"""
	DamageBase:int
	AmmoBase:int
	FireRareBase:float
	DamageAdd:float
	AmmoAdd:float
	"""This has nothing to do with the ammo capacity. I don't know what it is."""
	FireRateAdd:float
	CriticalRate:float
	MaxMissRate:float
	ShootRandAngle:int
	RetreatDistance:int
	MultiShootLineNum:int
	MultiShootFanAngle:int
	AttackRadius:int
	ArrowSpeedX:int
	DamageMinRatio:float
	RetreatMinRatio:float
	ShootFreeze:float
	ChargeTime:float
	NearAttackTriggerTime:float
	NearAttackHalfDegree:int
	NearAttackInnerFactor:float
	NearBladeHeight:int
	LimitedNumber:int
	PlaceRate:float
	CountDownTime:int
	CountDownTimeAdd:int #This field is literally never used
	PlaceRpgAttackRadius:int
	PlaceRpgDamageMinRatio:int
	PlaceRpgRetreat:int
	PlaceRPGRetreatMinRatio:int # Thanks, Mihoyo

#sys.exit(0)

textmap = load_textmap(
	merge_retranslation=True,
	load_mtl=True,
	overwrite_empty_english=True,
	make_empty_strings_null=False
)

def LoadWeaponDataV3(fileName:str="WeaponDataV3.tsv")->List[WeaponDataV3]:
	WeaponDataV3_tmp:List[WeaponDataV3] = []
	with open(fileName,'r',encoding='utf-8') as f:
		keys = f.readline().rstrip().split("\t")
		#def reverseKeys(l:List[str])
		while True:
			line = f.readline()
			if not line:
				break
			data = {}
			values = line.rstrip().split("\t")
			for i in range(len(values)):
				key = keys[i]
				val = values[i]
				if key=="AllowClientDrop" or key=="PersonateOn":
					data[key] = (val=="1")
				if key=="StarUpMeta":
					if ";" in val:
						data[key] = [int(x) for x in val[:-1].split(";")]
					else:
						data[key]=[int(val)]
				elif RepresentsInt(val):
					data[key]=int(val)
				elif RepresentsFloat(val):
					data[key]=float(val)
				else:
					data[key]=val
			WeaponDataV3_tmp.append(WeaponDataV3(**data))
	return WeaponDataV3_tmp

weaponData:List[WeaponDataV3] = LoadWeaponDataV3(os.path.join("GameData","WeaponDataV3.tsv"))
#print(weaponData[0])

output:List[str] = [
	"IMAGE\tENG NAME\tJAP NAME\tNAME TXTID\tWEAPON DESC\tDESC TXTID\tHAS_ENGLISH_DESC\t"
]
for weapon in weaponData:
	
	weaponName:str = "(Unused Weapon)"
	weaponName2:str = ""

	if weapon.DisplayTitle in textmap:
		weaponName = textmap[weapon.DisplayTitle][TEXTMAP_COLUMNS.ENGLISH]
		weaponName2 = textmap[weapon.DisplayTitle][TEXTMAP_COLUMNS.JAPANESE]
	
	tmp_out =  f"{weapon.DisplayImage}\t{weaponName}\t{weaponName2}\t{weapon.DisplayTitle}\t"

	if weapon.DisplayDescription in textmap:
		has_english = True
		txt_list = textmap[weapon.DisplayDescription]
		if txt_list[TEXTMAP_COLUMNS.ENGLISH]:
			weaponDesc = txt_list[TEXTMAP_COLUMNS.ENGLISH]
		else:
			weaponDesc = txt_list[TEXTMAP_COLUMNS.JAPANESE]
			has_english = False
		tmp_out += f"{weaponDesc}\t{weapon.DisplayDescription}\t{has_english}"
	else:
		tmp_out += "\t\tTrue"
	output.append(tmp_out)

with open("weaponData.tsv", mode="w", encoding="utf-8") as f:
	for line in output:
		f.write(line+"\n")