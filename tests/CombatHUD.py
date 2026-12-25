"""Compile the production enemy panel against a small recording HUD."""
from pathlib import Path
import argparse
import re
import subprocess
import tempfile

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("project",type=Path,help="Root of a trusted source tree with the Win64 patch applied")
args=parser.parse_args()
root=args.project/"unreal/SurvivalStarter/Source/SurvivalStarter"
code=(root/"SurvivalHUD.cpp").read_text()
duel=(root/"SurvivalDuel.cpp").read_text()
atlas=re.search(r'const TCHAR\* Extra=TEXT\("([^"]+)"\)',code)[1]
for a,b in [('::SectorWarning(', '\n}'),('::DuelLabel(', '\n}')]:
    text=duel.split(a)[1].split(b)[0]
    for label in re.findall(r'TEXT\("([^"]*)"\)',text):
        assert all(32<=ord(c)<=126 or c in atlas for c in label),label
print("PASS: all static duel and direction literals fit the packaged alphabet")
panel=code[code.index('void ASurvivalHUD::DrawDuel('):code.index('// Separate the defenders')]+ ' }'
# Only the engine interface is simulated. The label coordinates come directly from the game.
adapter=r"""
#include <algorithm>
#include <cassert>
#include <cmath>
#include <string>
#include <vector>
#define TEXT(x) x
using int32=int;
struct FString: std::string {
  using std::string::string;
  bool StartsWith(const char* x)const{return starts_with(x);}
  bool IsEmpty()const{return empty();}
  static FString Printf(const char*,const char*,int,int){return "HP";}
};
struct FLinearColor{float R,G,B;float A=1;};
namespace FMath{
  template<class T>T Min(T a,T b){return std::min(a,b);}
  template<class T>T Max(T a,T b){return std::max(a,b);}
  float Clamp(float x,float a,float b){return std::clamp(x,a,b);}
  int CeilToInt(float x){return int(std::ceil(x));}
}
struct Target {
  struct Stats{
    float Health=20;
    bool Telegraph=true;
    struct Profile{int HP=82;};
    Profile profile()const{return {};}
  } Brain;
  const char* EncounterName()const{return "Ork";}
};
struct ASurvivalCharacter{
  struct {int Pin=-1;} MapChoice;
  int Survey=0;
  struct {int count=1;} WildGroup;
  struct {Target value;const Target* Get()const{return &value;}} DuelTarget;
  FString DuelLabel() const {return "ATAK • Z DOŁU | MIECZ • NISKO";}
};
struct Box {float x,y,w,h;};
struct ASurvivalHUD{
  struct View {float SizeX=960,SizeY=540;} data,*Canvas=&data;
  struct {int Get(){return 1;}} SkillAtlas;
  int SkillWidths=0;
  bool atlas=true;
  bool LoadSkillAtlas(){return atlas;}
  std::vector<Box> panels,lines;
  void LedgerBox(FLinearColor,float x,float y,float w,float h){panels.push_back({x,y,w,h});}
  void LedgerText(FString,FLinearColor,float x,float y,void* =nullptr,float s=1){lines.push_back({x,y,1,16*s});}
  void DrawDuel(const ASurvivalCharacter&);
};
namespace DzTree{
  struct CanvasBrush{
    ASurvivalHUD& H;
    int a,b;
    float X,Y,S;
    void Text(FString,float x,float y,float h,FLinearColor,int,int,float w){H.lines.push_back({X+x,Y+y,w,h});}
  };
}
"""
test=r"""
/** Check both label lanes and their clearance from adjacent panels. */
int main(){
  for(int w:{960,1024,1280,1600,1920,2560,3440})
  for(int count:{1,3})for(bool atlas:{false,true})
  for(int pin:{-1,36})for(int survey:{0,4}){
    ASurvivalHUD h; h.data.SizeX=w;h.atlas=atlas;
    ASurvivalCharacter hero;hero.MapChoice.Pin=pin;hero.Survey=survey;hero.WildGroup.count=count;
    h.DrawDuel(hero);
    assert(h.panels.size()==5 && h.lines.size()==2);
    auto hp=h.panels[0],state=h.panels[1],bar=h.panels[2];
    assert(hp.y>(pin>=0&&survey?86:66) && hp.x>279 && hp.x+hp.w<w);
    assert(state.y>=hp.y+hp.h && bar.y+bar.h<state.y);
    assert(state.y+state.h<141 || state.x>364);
    assert(h.lines[0].y+h.lines[0].h<bar.y);
    for(int i:{0,1}){
      auto line=h.lines[i],p=h.panels[i];
      assert(line.x>p.x && line.y>=p.y && line.x+line.w<p.x+p.w && line.y+line.h<=p.y+p.h);
    }
  }
}
"""
with tempfile.TemporaryDirectory() as t:
    path=Path(t)/'fight.cpp'
    path.write_text(adapter+panel+test)
    exe=path.with_suffix('')
    subprocess.run(['g++','-std=c++20','-Wall','-Werror','-fsanitize=undefined',str(path),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
    print("PASS: 112 panel layouts including lone opponent, map pins, trackers and fallback baselines")
