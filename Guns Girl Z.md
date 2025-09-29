Guns Girl Z (or Honkai Impact 2nd as I like to call it) shut down in summer 2021. The update servers still work for some reason.
Unlike HI3 and GI this game doesn't use vmprotect or any sort of encryption so it's relatively easy to inspect.

1. Download the apk from QooApp
2. Extract it and grab lib/arm64-v8a/libil2cpp.so and assets/bin/Data/Managed/Metadata/global-metadata.dat
3. Dump the functions using il2cppInspector
4. Wait 2 hours or so until it finishes importing into IDA or Ghidra

What I'm interested in is the cutscene playback. This class is called "MonoStoryDialog". StoryGeneralLogic.ShowStory() calls this class.
And going backwards we get to StoryGeneralLogicData.LoadFromFile().

So how do we attach to the game?

5. With a rooted device, copy the correct frida-server bin to /data/local/tmp (or somewhere you can execute files), then `chmod +x frida-server-***`. Alternatively you can install the Magisk module but some other games will check if Frida is running and force close themselves so the standalone gadget is better.
6. Install node & python on a linux distro (or use windows, but I'm not going to support windows)
7. create a new folder and paste this:

tsconfig.json
```json
{
  "compilerOptions": {
    "target": "esnext",
    "lib": [
      "es2020","dom"
    ],
    "experimentalDecorators": true,
    "module": "commonjs",
    "allowJs": true,
    "noEmit": true,
    "esModuleInterop": true,
    "strict": true,
    "skipLibCheck": true
  }
}
```

package.json
```json
{
  "name": "hi24evr",
  "main": "index.ts",
  "version": "1.0.0",
  "private": true,
  "scripts": {
    "build": "node_modules/.bin/frida-compile -o _.js -w index.ts",
    "attach": "run() { frida -U \"$1\" -l _.js --runtime=v8; }; run",
    "spawn": "run() { frida -U -f \"$1\" -l _.js --no-pause --runtime=v8; }; run",
  },
  "devDependencies": {
    "@types/frida-gum": "^17.1.0",
    "frida-compile": "^10.2.4",
    "frida-il2cpp-bridge": "*"
  }
}
```

index.ts
```ts
import "frida-il2cpp-bridge";

Il2Cpp.perform(() => {
    console.log(Il2Cpp.unityVersion);
    
    //Dump data.all!
    Il2Cpp.trace()
        .assemblies(Il2Cpp.Domain.assembly('Assembly-CSharp'))
        .filterClasses(klass=>klass.type.name=="MoleMole.AssetBundleManagerV2")
        .filterMethods(method => method.name == "LoadData")
        .and()
        .attach("detailed");

    
})
```

8. Now do `npm install` to install all the dependencies.
9. To compile the file, `node_modules/.bin/frida-compile -o _.js -w index.ts`. It will run forever and automatically refresh on your device when you save.
10. `adb shell` or use terminal emu on device, `su`, `cd /data/local/tmp`, `./frida-gadget`
11. And finally to attach to honkai 2, `frida -U -f com.miHoYo.HSoDv2JPOriginalEx -l _.js --no-pause --runtime=v8 > output.txt`. It's being piped to output.txt because the storydata table will be printed to the console as .tsv and we need it. All the text will also be dumped this way.
12. After the game reaches the title screen you can do `pkill frida` in another terminal.

If 'frida-compile' doesn't work, do `npm bin frida-compile` to find the location of where it was installed. It might be different on your OS.

Afterwards just repeat steps 10-12 to dump data when there is a new update.

## Dumping files the game doesn't normally load
PartnerStoryData was removed from the game so now we dump it manually by asking the game to load it for us! Yes, it's that easy. Since it's done at runtime you'll have to edit the script while it's already attached and on the title screen and frida will automatically run it when you save.
```csharp

Il2Cpp.perform(() => {
    console.log(Unity.version);
    var img = Il2Cpp.Domain.assemblies['Assembly-CSharp'].image;
    var AssetBundleManagerV2 = img.classes['MoleMole.AssetBundleManagerV2']

    Il2Cpp.GC.choose(AssetBundleManagerV2).forEach((instance: Il2Cpp.Object) => {
        const pss = instance.methods.LoadData.invoke<Il2Cpp.Object>(Il2Cpp.String.from("Data/PartnerStoryData"))
        console.log(pss)
    });
});
```

# Junk section

TODO: Dump the tables of what each story chapter loads what. It probably calls `MoleMole.LocalizationGeneralLogicData.GetTextByID`


```csharp
///Game loads all stories on boot
MoleMole.StoryGeneralLogicData.LoadFromFileByName("Data/StoryMainData", &Dict)
MoleMole.StoryGeneralLogicData.LoadFromFileByName("Data/StorySubData", &Dict)
MoleMole.StoryGeneralLogicData.LoadFromFileByName("Data/StoryExtData", &Dict)
MoleMole.StoryGeneralLogicData.LoadFromFileByName("Data/StoryInsideData", &Dict)

A storyData.tsv:
DialogueID	Type	UnLockLevelID	DialogueText	Repeatable	ChoiceID	RoleID	RoleStorySide	faceid	RoleMotion	isMotionFirst	RoleDelay	ItemShowCaseID	CGID	BGID	EffectID	isEffectFirst	EffectDelay	EffectDuration	SoundID	SoundDelay	SoundDuration	BGMID

//Then it's converted into StoryItemV2

new StoryItemV2(System.Int32 storyID, System.Int32 type, System.Collections.Generic.List<System.Int32> unlockLevelIDs, System.Int32 storyText, System.Boolean repeatable, System.Int32 choiceID, System.Int32 roleID, System.Int32 roleStorySide, System.Int32 roleFace, System.Int32 roleMotion, System.Int32 isMotionFirst, System.Single roleDelay, System.String itemShowCaseID, System.String cGID, System.String bGID, System.Int32 effectID, System.Int32 isEffectFirst, System.Single effectDelay, System.Int32 effectDuration, System.Int32 soundID, System.Single soundDelay, System.Int32 soundDuration, System.Int32 changeBGM);
```

Stuff I found
```
Starting chapter
DialogueID	Type	UnLockLevelID	DialogueText	Repeatable	ChoiceID	RoleID	RoleStorySide	faceid	RoleMotion	isMotionFirst	RoleDelay	ItemShowCaseID	CGID	BGID	EffectID	isEffectFirst	EffectDelay	EffectDuration	SoundID	SoundDelay	SoundDuration	BGMID
1152	2	0	TEXT94188	0	0	111	1	5	0	0	0	0	0	0	0	0	0	0	0	0	0	0
1152	2	0	TEXT94189	0	0	111	1	5	0	0	0	0	0	0	0	0	0	0	0	0	0	0
1152	2	0	TEXT94190	0	0	111	1	5	0	0	0	0	0	0	0	0	0	0	0	0	0	0
1152	2	0	TEXT94191	0	0	111	1	3	0	0	0	0	0	0	0	0	0	0	0	0	0	0
1152	2	0	TEXT94192	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0
1152	2	0	TEXT94193	0	0	111	1	2	0	0	0	0	0	0	0	0	0	0	0	0	0	0
1152	2	0	TEXT94194	0	0	111	1	2	0	0	0	0	0	0	0	0	0	0	0	0	0	0
1152	2	0	TEXT94195	0	0	111	1	1	0	0	0	0	0	0	0	0	0	0	0	0	0	0
1152	2	0	TEXT94196	0	0	111	1	3	0	0	0	0	0	0	0	0	0	0	0	0	0	0
1152	2	0	TEXT94197	0	0	111	1	2	0	0	0	0	0	0	0	0	0	0	0	0	0	0
1152	2	0	TEXT94198	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0
1152	2	0	TEXT94199	0	0	111	1	1	0	0	0	0	0	0	0	0	0	0	0	0	0	0


MoleMole.StoryGeneralLogic.CheckNormalLevelEndStory(bool isReplay)
calls StoryGeneralLogicData.GetAllSubStorys()
```

Internally stories are converted to StoryItemV2

```csharp
enum MoleMole.PlayBackStoryTitleData.Types : System.Enum
{
    System.Int32 value__; // 0x10
    static MoleMole.PlayBackStoryTitleData.Types MianLine = 1;
    static MoleMole.PlayBackStoryTitleData.Types Extend = 2;
    static MoleMole.PlayBackStoryTitleData.Types Character = 3;
    static MoleMole.PlayBackStoryTitleData.Types LifeExtend = 4;
    static MoleMole.PlayBackStoryTitleData.Types Extra = 5;
    static MoleMole.PlayBackStoryTitleData.Types KyusyoDlc = 6;
}
```

```

PlayBackStoryTitleData.SetData() <- Sets the story data
MoleMole.MonoLibraryStoryRightItem1.PlayAllStory()
Calls System.IO.Directory.SearchData.get_Count()
```

When you play through the game it calls `MoleMole.StoryGeneralLogicData.InitStorysByLevelMetaId(int levelMetaId, &list<int> ltStoryIds, &list<int> ltStoryTypes)`
It starts at 1.
There's an iterator somewhere that goes through List<MoleMole.StoryItemV2> and calls get_Value()


# Dumping the music
Music database is stored inside the WsData class.

Unlike LoadData, audio is stored in an unencrypted container named 'general_wsdata', you can open it using AssetStudio.

If you want to dump it using the game anyways (in case they ever encrypt it):
```js
Il2Cpp.trace()
	    .assemblies(Il2Cpp.Domain.assemblies['Assembly-CSharp'])
	    .filterClasses(klass=>klass.type.name=="MoleMole.AssetBundleManagerV2")
	    .filterMethods(method => method.name == "LoadAsset")
		//.filterParameters(param => param.name.includes("Ws"))
	    .commit()
	    .detailed()
	    .build();
```

Digging through the dumped music database... 

A file like `Pck_Bgm_001_010.pck` contains 10 files with their own filenames like `Bnk_Bgm_001`, which then contains a file with an ID of `1017959493`, which then points to the actual filename of `BGMS\BGM_001_SHOPSATION.wav`. Yeah. It's stupid.

Anyways, now that we know the filenames we can begin to extract.

Note that the BNK container does not use the actual filenames. Files will be reduced to hexidecimal... For example, the ID `1017959493` is now named `3CACD445`.

`adb pull /sdcard/Android/data/com.miHoYo.HSoDv2JPOriginalEx/files/Res/StreamingAssets/Audio/WwisePck/`

use this quickbms script to dump... Save it as ggz.quickbms
```
IDString "AKPK" # reversed string for endianess swap
Get HDRSIZE long
Get DUMMY long # version? (always =1)
Get GROUPS_HEADER_DATA_SIZE long
Get BKHD_HEADER_SIZE long
Get RIFF_HEADER_SIZE long
GoTo GROUPS_HEADER_DATA_SIZE 0 SEEK_CUR
Get GROUP_NAME string
Set EXT string "bnk"
CallFunction ExtractBlock
Set EXT string "xma"
CallFunction ExtractBlock

##########################
StartFunction ExtractBlock
 Get BLOCK_NUM_ENTRIES long
 For I = 0 < BLOCK_NUM_ENTRIES
  Get ENTRY_ID long
  Get ENTRY_BLOCK_SIZE long
  Get ENTRY_SIZE long
  Get ENTRY_OFFSET long
  Get GROUP_ID long
  String FULLNAME p= "%08X.%s" ENTRY_ID EXT
  Math ENTRY_OFFSET *= ENTRY_BLOCK_SIZE
  Log FULLNAME ENTRY_OFFSET ENTRY_SIZE
 Next I
EndFunction
##########################
```


I'm lazy and since filenames are guarenteed to have a unique ID this is basically all that's needed to restore the filenames
```python
#!/usr/bin/env python3.8

from cgitb import text
import xml.etree.ElementTree as ET
import os
import json
import sys

class AudioDataStruct():
    def __init__(self,id_:int,filename_:str):
        self.id=id_
        self.realFileName=filename_

def slugify(value:str):
	return "".join([x if x.isalnum() else " " for x in value])
	
x = ET.parse("SoundbanksInfo.xml")
#999 years in python knowledge
#Index filename by hex ID, cut off the slash and extension.
fNames = {'{:X}'.format(int(e.attrib['Id'])): e.find("ShortName").text.split("\\")[-1][:-4] for e in x.getroot().find('StreamedFiles').iter('File')}

bnkNames = {}
for sndbnk in x.getroot().find("SoundBanks").iter("SoundBank"):
    a = sndbnk.find("ReferencedStreamedFiles")
    if a:
        bnkNames[sndbnk.find("ShortName").text[4:]]='{:X}'.format(int(a.find("File").attrib['Id']))

#Find the translated names of the songs...
textMap = {}
with open("TextMap_aio.tsv",'r') as f:
    f.readline() # skip line 1
    while True:
        line = f.readline()
        if not line:
            break
        line=line.split('\t')
        line[-1]=line[-1].rstrip() #Strip newline char
        textMap[int(line[0])]=line[1:]

musicInfo = {}
with open("MiscData.json",'r') as f:
    j = json.load(f)['BGMList']
    for d in j:
        k=int(d['Name'][4:])
        pckName = d['PckFile'][4:]
        if k in textMap and pckName in bnkNames:
            musicInfo[bnkNames[pckName]]=textMap[k][0]

for f in os.listdir('output_ogg'):
    name,ext = os.path.splitext(f)
    if name in fNames:
        newName = fNames[name]
        print(newName)
        if name in musicInfo:
            newName+=" - "+slugify(musicInfo[name])
        #os.rename(os.path.join("output_ogg",f),os.path.join("output_ogg",newName+ext))
        print("Renamed "+name+" -> "+newName)
```

# Mapping the music to cutscenes
The cutscenes use numbers instead of filenames, making the dumped music worthless without a database.

Where is this database stored? Let's find out...

DLCStoryGeneralLogicData.Show() -> Spawns an instance of MonoUIStoryV2View -> MonoUIStoryV2View.PlayStory() -> PlayBGM(StoryItemV2) -> WsBusBgm.Action.Play(int StoryItemV2.get_changeBGM())

The base WsBusBgm class is static and seems to have a list of all the BGM IDs.
```csharp
static System.Collections.Generic.List<System.Int32> _defautBgmIds; // 0x8
static System.Collections.Generic.List<System.Int32> _caseSirinBgmIds; // 0x10
static System.Collections.Generic.List<System.String> _loadedBankNames; // 0x18
```

`Play(int bgmId)` is just a wrapper for `Play(System.Int32 bgmId, WsBusBgm.Situation situation)`, but where the situation is loaded from is a mystery? Oh well, we can just assume it's 0.

```csharp
// Assembly-CSharp.dll
enum WsBusBgm.Situation : System.Enum
{
    System.Int32 value__; // 0x10
    static WsBusBgm.Situation Default = 0;
    static WsBusBgm.Situation DefaultSoft = 1;
    static WsBusBgm.Situation IntoMenu = 2;
    static WsBusBgm.Situation IntoLevel = 3;
    static WsBusBgm.Situation BossShowUp = 4;
    static WsBusBgm.Situation BossStateChanged = 5;
    static WsBusBgm.Situation BossDie = 6;
    static WsBusBgm.Situation CaseSirin = 7;
    static WsBusBgm.Situation StoryBgmCrossShort = 8;
}
```

# Live2D

## Extract Live2D
Tools needed: HxD, AssetStudio, UABE (https://github.com/SeriousCache/UABE/releases)

0. You should have extracted all the assets by now. The partner folder inside the character portraits shows each character ID and you need this to find the Live2D.
1. Use your trusty tool AssetStudio to load everything from the assets folder (the one from apk, not external), then search for the character ID. For this example I use 1083 for Kyuujou.
2. Extract cdi3, model3, physics3, and then right click the model3 within AssetStudio and show original file. note down this file (or just keep it highlighted)
3. Open UABE, open the previous highlighted file. Somewhere there will be a moc.asset file, like 1083.moc.asset. click on it, export raw.
4. Now open HxD and drag this file into the window. Delete all before "MOC3" on the right and save, then rename the file to the ID of the character dot moc3 (like 1083.moc3)
5. open 1083.model3.json and fix the textures path

## Render Live2D

Terms of service? What's that?

1. Download https://github.com/TSKI433/hime-display and install
2. Set it to windowed, black blackground
3. open your live2d and record it with OBS.
4. You can use the recorded video with blend: additive in your favorite game engine to cheat paying for live2d SDK

# AES KEY
For data_all.unity3d

Shoutouts to HS Discord!

```
89 83 83 10 3a 0f d9 52 ea 9f 3c 14 50 9c 56 92 a4 6e ab bf 46 1a 54 ac b2 7e 82 a7 99 6d 35 b8
iv 81 e0 ca d4 a5 df 51 da 37 ba 49 ee cc 8a 4f fe
```

# Data locations

## Databases
Most stuff is in data_all (use hg2-downloader). Main Menu quote IDs are located in the Live2D json for some reason.

## Assets

menusv2/map/figure contains all cutscene portraits

menusv2/map/comicstory contains all cutscene backgrounds

assets/mayaproject/sourceimages/scene contains stage assets. It is better to use Sprite instead of Texture2D because Texture2D is a sprite sheet with no structure to the sizes.
