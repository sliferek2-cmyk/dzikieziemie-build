"""Run production ledger methods against a recording canvas without Unreal."""
from pathlib import Path
import tempfile
import subprocess

ROOT = Path(__file__).resolve().parents[1]
HUD = (ROOT / 'unreal/SurvivalStarter/Source/SurvivalStarter/SurvivalHUD.cpp').read_text(encoding='utf-8-sig')

def extract(start, end):
    """Extract the exact implementation to prevent test-only rendering rules."""
    first = HUD.index(start)
    return HUD[first:HUD.index(end, first)]

STUB = r'''
#include <algorithm>
#include <cassert>
#include <string>
#define TEXT(x) x
using int32=int;
using UFont=int;
struct FString:std::string {
    using std::string::string;
    /** Test literal membership. */
    bool Contains(const char* x)const{return find(x)!=npos;}
    /** Substitute the value label for a canvas call count. */
    static FString Printf(const char*,float){return "value";}
};
struct FLinearColor{float R,G,B,A=1;};
namespace FMath {using std::max; /** Clamp gauge fill. */
float Clamp(float x,float low,float high){return std::clamp(x,low,high);}
/** Prevent negative text bounds. */
float Max(float x,float y){return max(x,y);}}
struct ASurvivalHUD;
struct Cursor {
    float x=0,y=0;
    /** Report the simulated viewport coordinates. */
    bool GetMousePosition(float& a,float& b){a=x;b=y;return true;}
};
struct Atlas {/** Stand in for a loaded texture. */ int Get(){return 1;}};
struct View {int SizeX=1600;};
struct ASurvivalHUD{
    View viewport,*Canvas=&viewport;
    Atlas SkillAtlas;
    int SkillWidths=0,labels=0,lines=0,rects=0,raw=0,icons=0,scenes=0,last=0;
    bool ready=true;
    float width=0;
    Cursor pc;
    /** Report atlas availability. */
    bool LoadSkillAtlas(){return ready;}
    /** Return the viewport input fixture. */
    Cursor* GetOwningPlayerController(){return &pc;}
    /** Count fallback labels. */
    template<class... T>void DrawText(T...){raw++;}
    /** Count engraved corner strokes. */
    template<class... T>void DrawLine(T...){lines++;}
    /** Measure the final gauge fill. */
    void DrawRect(FLinearColor,float,float,float w,float){rects++;width=w;}
    void Stamp(int,float,float,float,FLinearColor);
    bool OverCell(float,float,float,float);
    void LedgerBox(FLinearColor,float,float,float,float);
    void LedgerText(const FString&,FLinearColor,float,float,UFont* =nullptr,float=1,bool=false);
    void DrawVital(const FString&,float,float,const FLinearColor&);
};
namespace DzTree{
constexpr FLinearColor Bone{1,1,1},Rust{1,0,0},Gold{1,1,0},Wire{0,0,0};
struct CanvasBrush{
    ASurvivalHUD& H;
    int atlas,width,x,y,s;
    /** Count atlas labels. */
    template<class... T>void Text(T...){H.labels++;}
    /** Count visible forest backdrops. */
    template<class... T>void Blit(T...){H.scenes++;}
    /** Record the final gauge symbol. */
    void Icon(int id,float,float,float,FLinearColor){H.icons++;H.last=id;}
};}
'''
CHECK = r'''
/** Cover hover edges, glyph fallback, undersized panels and clamped vitals. */
int main(){
    ASurvivalHUD H;
    using namespace DzTree;
    H.LedgerBox(Wire,0,0,-1,50);assert(!H.rects);
    H.LedgerBox(Wire,0,0,110,50);assert(H.rects==3 && !H.scenes);
    H.LedgerBox(Wire,0,0,450,150);assert(H.lines==10 && H.scenes==1);
    H.LedgerText("Plecak",Bone,0,0);H.LedgerText("a\nb",Bone,0,0);
    assert(H.raw==1 && H.labels==1);
    assert(H.OverCell(0,0,20,20));H.pc.x=20;assert(!H.OverCell(0,0,20,20));
    H.DrawVital("HP",-5,25,Bone);assert(H.width==0 && H.labels==4 && H.last==18);
    H.DrawVital("Food",110,53,Bone);assert(H.width==200 && H.last==0);
    H.DrawVital("Water",50,81,Bone);assert(H.width==100 && H.last==22);
    H.DrawVital("Stamina",80,109,Bone);assert(H.icons==8 && H.last==14);
    H.ready=false;H.Stamp(2,0,0,22,Gold);H.LedgerText("Fallback",Bone,0,0);
    assert(H.icons==8 && H.raw==2);
}
'''
def main():
    """Compile the real methods and run the assertions in a fresh directory."""
    with tempfile.TemporaryDirectory() as tmp:
        cpp = Path(tmp) / 'ledger.cpp'
        cpp.write_text(STUB + extract('void ASurvivalHUD::LedgerText','/** Compose from owner') +
                       extract('void ASurvivalHUD::DrawVital','/** Samples the local') + CHECK)
        subprocess.run(['g++','-std=c++20','-Wall','-Werror','-fsanitize=undefined',str(cpp),'-o',str(cpp.with_suffix(''))],check=True)
        subprocess.run([str(cpp.with_suffix(''))],check=True)
        print('PASS: ledger panels, labels, cursor, stamps and gauges')

if __name__ == '__main__':
    main()
