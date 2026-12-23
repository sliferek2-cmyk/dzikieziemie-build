using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

/// <summary>Offline Win64 atlas for the ledger. Only the local build uses the installed fonts.</summary>
public sealed class SkillArt {
    const int Side=2048;
    readonly Random rng=new Random(731);
    readonly Bitmap sheet=new Bitmap(Side,Side,PixelFormat.Format32bppArgb);
    Graphics g;
    readonly Color gold=Color.FromArgb(224,176,101), brass=Color.FromArgb(142,112,72);
    readonly Color ink=Color.FromArgb(10,17,19), white=Color.White;
    /// <summary>Stroke a polyline with rounded terminals in atlas coordinates.</summary>
    void Line(Color c,float w,params float[] xy){
        var points=new PointF[xy.Length/2];
        for(int i=0;i<points.Length;i++)points[i]=new PointF(xy[i*2],xy[i*2+1]);
        using(var p=new Pen(c,w)){p.StartCap=p.EndCap=LineCap.Round;p.LineJoin=LineJoin.Round;g.DrawLines(p,points);}
    }
    /// <summary>Outline a medallion or astronomical ring.</summary>
    void Ring(Color c,float x,float y,float r,float w){
        using(var p=new Pen(c,w))g.DrawEllipse(p,x-r,y-r,2*r,2*r);
    }
    /// <summary>Fill a circular plate.</summary>
    void Disc(Color c,float x,float y,float r){
        using(var b=new SolidBrush(c))g.FillEllipse(b,x-r,y-r,2*r,2*r);
    }
    /// <summary>Radial mist with a transparent edge.</summary>
    void Glow(Color c,float x,float y,float rx,float ry){
        using(var path=new GraphicsPath()){
            path.AddEllipse(x-rx,y-ry,rx*2,ry*2);
            using(var b=new PathGradientBrush(path)){
                b.CenterColor=c;b.SurroundColors=new[]{Color.FromArgb(0,c)};
                g.FillPath(b,path);
            }
        }
    }
    /// <summary>Irregular conifer silhouettes at one depth.</summary>
    void Forest(int y,int height,Color c){
        for(int x=-40;x<1130;x+=rng.Next(10,30)){
            float h=height*(.32f+(float)rng.NextDouble()*.68f);
            float top=y-h-(float)Math.Cos(x*.008)*44;
            Line(c,3,x,top,x,860);
            for(float i=2;i<h;i+=2){
                float half=i*(.035f+.13f*(float)rng.NextDouble());
                Line(c,2,x-half,top+i+half*.7f,x,top+i,x+half,top+i+half*.6f);
            }
        }
    }
    /// <summary>Carve a tapering split trunk with short thorn-like lateral growth.</summary>
    void Bough(float x,float y,double a,float n,float w,int depth){
        float u=x+(float)Math.Cos(a)*n, v=y+(float)Math.Sin(a)*n;
        float m=(x+u)*.5f+rng.Next(-5,6);
        Line(ink,w,x,y,m,(y+v)*.5f,u,v);
        if(w>6)Line(Color.FromArgb(63,147,138,101),1,x-w*.38f,y,m-w*.32f,(y+v)*.5f,u-w*.28f,v);
        if(depth<1)return;
        Bough(u,v,a+(rng.NextDouble()-.5)*.8,n*.83f,w*.72f,depth-1);
        Bough(u,v,a+(rng.Next(2)==0?1:-1)*(.35+rng.NextDouble()*.72),n*.73f,w*.55f,depth-1);
    }
    /// <summary>Etched night landscape, lunar disc, pines, roots and drifting cinders.</summary>
    void Landscape(){
        g.SetClip(new Rectangle(0,0,1600,900));
        g.FillRectangle(new SolidBrush(ink),0,0,1600,900);
        Glow(Color.FromArgb(63,91,92),548,468,750,515);
        Glow(Color.FromArgb(64,211,175,112),550,374,223,248);
        Disc(Color.FromArgb(128,189,180,139),550,374,99);
        for(int i=0;i<80;i++)Glow(Color.FromArgb(rng.Next(12,48),30,44,47),rng.Next(100,1050),rng.Next(245,645),rng.Next(90,390),rng.Next(12,48));
        Forest(635,220,Color.FromArgb(33,50,53));
        Glow(Color.FromArgb(66,140,165,155),510,609,700,110);
        Forest(762,310,Color.FromArgb(19,33,36));
        Forest(865,217,ink);
        for(int i=0;i<6;i++)Bough(550,745,-1.59+(i-2.5)*.29,99,19,8);
        for(int i=0;i<15;i++)Bough(550,735,i%2==0?.26:2.9,66,8,4);
        for(int i=0;i<7;i++){
            int u=rng.Next(466,631),v=rng.Next(303,381);
            Line(ink,2,u-9,v-3,u-4,v-3,u,v,u+4,v-5,u+9,v-6);
        }
        for(int i=0;i<610;i++){
            int x=rng.Next(36,1060),y=rng.Next(150,810);
            Disc(Color.FromArgb(rng.Next(30,178),240,175,83),x,y,rng.Next(3)*.65f+.3f);
        }
        using(var fade=new LinearGradientBrush(new Rectangle(0,0,1600,900),ink,ink,90f)){
            fade.InterpolationColors=new ColorBlend{Positions=new float[]{0,.14f,.38f,.64f,.91f,1},Colors=new[]{ink,ink,Color.FromArgb(0,ink),Color.FromArgb(10,ink),ink,ink}};
            g.FillRectangle(fade,0,0,1600,900);
        }
        using(var edge=new LinearGradientBrush(new Rectangle(0,0,1600,900),ink,ink,0f)){
            edge.InterpolationColors=new ColorBlend{Positions=new float[]{0,.16f,.51f,.69f,1},Colors=new[]{ink,Color.FromArgb(5,ink),Color.FromArgb(0,ink),ink,ink}};
            g.FillRectangle(edge,0,0,1600,900);
        }
        for(int i=0;i<60000;i++)Disc(Color.FromArgb(8,230,212,176),rng.Next(1600),rng.Next(900),.58f);
        for(int i=0;i<3;i++)Ring(Color.FromArgb(54,199,168,103),550,374,111+i*7,1);
        for(int i=0;i<72;i++){
            double a=i*Math.PI/36;float x=(float)Math.Cos(a),y=(float)Math.Sin(a);
            float r=i%6==0?144:130;
            Line(Color.FromArgb(116,206,171,113),1,550+120*x,374+120*y,550+r*x,374+r*y);
        }
        Line(brass,1,44,124,1556,124);Line(brass,1,44,815,1556,815);
        using(var b=new SolidBrush(Color.FromArgb(18,26,28)))g.FillRectangle(b,1080,152,470,632);
        Glow(Color.FromArgb(65,118,86,47),1315,245,226,150);
        using(var pen=new Pen(Color.FromArgb(122,brass)))g.DrawRectangle(pen,1080,152,470,632);
        for(int i=0;i<4;i++){
            int x=i%2==0?1080:1550,y=i<2?152:784,dx=x==1080?1:-1,dy=y==152?1:-1;
            Line(gold,2,x+dx*35,y,x,y,x,y+dy*35);Line(brass,1,x+dx*18,y,x,y+dy*18);
        }
        g.ResetClip();
    }
    /// <summary>Each socket is an etched metal ring with a contrasting hub and rivets.</summary>
    void Socket(int state){
        Color c=new[]{Color.FromArgb(104,120,119),gold,Color.FromArgb(113,216,185),Color.FromArgb(208,140,76)}[state];
        Disc(ink,0,0,54);Glow(Color.FromArgb(90,c),0,0,52,52);
        Ring(c,0,0,53,2);Ring(Color.FromArgb(170,c),0,0,47,1.3f);
        for(int i=0;i<4;i++){
            Line(c,2,-6,-53,0,-61,6,-53,0,-47,-6,-53);
            Disc(c,0,-53,2.4f);
            g.RotateTransform(90);
        }
    }
    /// <summary>Hand-drawn, independent symbols for each node of the four paths.</summary>
    void Rune(int id){
        Color c=white;
        switch(id){
            case 0: for(int j=0;j<3;j++)Line(c,4,-14-5*j,-5+13*j,0,-26+11*j,14+5*j,-5+13*j);Line(c,4,0,-23,0,28);break;
            case 1: Line(c,5,-21,25,11,-22);Line(c,4,-3,-9,-18,-15,-24,-5,-26,4,-20,11,0,-3,8,3,14,-7,7,-13);break;
            case 2: Line(c,4,-3,-28,9,-12,8,-2,18,-10,21,6,16,19,0,27,-15,21,-22,5,-13,-10,-10,-1,-3,-15,-3,-28);Line(c,3,-7,20,1,4,7,18);break;
            case 3: Line(c,4,0,27,-23,5,-14,-19,1,-29,17,-16,23,5,0,27,-6,-10,1,-29);Line(c,3,-23,5,-6,-10,23,5,0,27,9,-5,17,-16);break;
            case 4: Line(c,5,-20,25,9,-15);Line(c,4,-28,-17,-10,-21,9,-15,22,0,27,17,9,-7,-12,-15,-28,-17);break;
            case 5: for(int j=0;j<6;j++){Line(c,3,0,0,0,-29,-1,-16,-9,-23);Line(c,3,0,-16,9,-23);g.RotateTransform(60);}break;
            case 6: Line(c,4,-26,-12,26,-12,16,0,6,2,6,10,19,18,-17,18,-7,9,-8,3,-19,0,-26,-12);Line(c,3,-13,-19,18,-19);break;
            case 7: Line(c,6,-21,25,5,-9);Line(c,4,-14,-17,-5,-27,24,-6,16,5,-14,-17);Line(c,2,-6,-21,15,-5);break;
            case 8: Ring(c,0,0,19,4);Ring(c,0,0,8,3);for(int j=0;j<8;j++){Line(c,6,0,-20,0,-26);g.RotateTransform(45);}break;
            case 9: Line(c,4,-22,-19,0,-26,22,-19,19,5,12,17,0,27,-13,16,-20,3,-22,-19);Line(c,3,0,-25,0,21,-10,9,-13,-8,0,-13);break;
            case 10: for(int j=0;j<2;j++){g.ScaleTransform(-1,1);Line(c,4,-22,24,16,-14,22,-25,11,-18,-14,10);Line(c,4,-22,4,-3,22);}break;
            case 11: Line(c,4,-12,15,-21,9,-23,-10,-13,-23,0,-27,14,-23,23,-10,21,9,12,15,12,24,-12,24,-12,15);Ring(c,-10,-3,5,4);Ring(c,10,-3,5,4);Line(c,3,-4,15,-4,22);Line(c,3,4,15,4,22);break;
            case 12: Line(c,4,-18,25,16,-19,24,-27,22,-12,-11,19);Line(c,4,-23,2,1,24);break;
            case 13: Line(c,4,0,-28,0,26,-19,8,0,17,19,8,0,26);Line(c,4,-20,-12,20,-12);Ring(c,0,-21,6,3);break;
            case 14: Line(c,4,-24,14,-5,-25,0,-5,12,-16,5,5,23,0,-4,27,-2,10,-24,14);break;
            case 15: Line(c,4,-23,-25,-7,-17,5,0,-7,17,-23,25,-23,-25);Line(c,3,-30,0,28,0,18,-9,28,0,18,9);break;
            case 16: Line(c,4,-21,26,13,-12,19,-28,4,-22,-14,3,-18,17,4,13,16,-6,2,-4);break;
            case 17: Line(c,4,-30,0,-14,-14,0,-17,14,-14,30,0,14,14,0,17,-14,14,-30,0);Ring(c,0,0,10,3);Disc(c,0,0,4);break;
            case 18: Line(c,4,0,25,-24,0,-26,-15,-17,-23,-7,-21,0,-13,8,-21,18,-23,26,-15,24,0,0,25);Line(c,3,-21,0,-8,0,-4,-7,3,9,7,0,23,0);break;
            case 19: for(int j=0;j<2;j++){g.ScaleTransform(-1,1);Line(c,4,0,-26,0,-11,7,-19,15,-16,25,9,19,21,6,16,4,-4,0,-10);}break;
            case 20: Disc(c,0,0,6);for(int j=0;j<8;j++){Line(c,3,0,-29,-5,-13,0,-8,5,-13,0,-29);g.RotateTransform(45);}break;
            case 21: Line(c,4,-23,-24,17,-24,17,15,-14,15,-20,20,17,20,17,26,-21,26,-25,19,-23,-24);Line(c,3,-14,-14,8,-14);Line(c,3,-14,-5,3,-5);break;
            case 22: Line(c,4,-10,-25,10,-25,7,-21,7,-6,22,13,19,23,-19,23,-22,13,-7,-6,-7,-21,-10,-25);Line(c,4,-15,6,15,6);Disc(c,3,14,3);break;
            case 23: Line(c,4,0,-29,9,-8,27,0,9,7,0,29,-9,7,-27,0,-9,-8,0,-29);Ring(c,0,0,5,3);break;
        }
    }
    /// <summary>Rasterize two local typefaces and measure exact advances in half-pixels.</summary>
    void Alphabet(byte[] widths,int face) {
        const string extra="ąćęłńóśźżĄĆĘŁŃÓŚŹŻ•—–−";
        using(var f=new Font(face==0?"Segoe UI":"Georgia",34f,FontStyle.Regular,GraphicsUnit.Pixel))
        using(var fmt=(StringFormat)StringFormat.GenericTypographic.Clone()){
            fmt.FormatFlags|=StringFormatFlags.MeasureTrailingSpaces;
            for(int i=0;i<95+extra.Length;i++){
                string s=(i<95?(char)(i+32):extra[i-95]).ToString();
                float w=g.MeasureString(s,f,200,fmt).Width;
                if(w<1 || w>48)throw new InvalidDataException("Font size");
                widths[face*128+i]=(byte)Math.Round(w*2);
                g.DrawString(s,f,Brushes.White,2+50*(i%32),1430+face*238+56*(i/32),fmt);
            }
        }
    }
    /// <summary>Allocate the sheet once and emit raw BGRA, matching the game's other catalogues.</summary>
    public void Build(string file){
        var widths=new byte[256];
        using(sheet)
        using(g=Graphics.FromImage(sheet)){
            g.SmoothingMode=SmoothingMode.AntiAlias;
            g.TextRenderingHint=System.Drawing.Text.TextRenderingHint.AntiAliasGridFit;
            Landscape();
            for(int i=0;i<30;i++){
                g.ResetTransform();
                g.TranslateTransform(64+128*(i%16),964+128*(i/16));
                if(i<24)Rune(i);
                else if(i<28)Socket(i-24);
                else if(i==28)Glow(Color.FromArgb(188,255,255,255),0,0,63,63);
                else {Ring(white,0,0,57,2);for(int k=0;k<8;k++){Line(white,3,0,-59,0,-52);g.RotateTransform(45);}}
            }
            g.ResetTransform();
            Alphabet(widths,0);Alphabet(widths,1);
            g.Flush();
            if(sheet.GetPixel(64,964).A==0 || sheet.GetPixel(1081,153).A==0)throw new InvalidDataException("Empty atlas");
            var bits=sheet.LockBits(new Rectangle(0,0,Side,Side),ImageLockMode.ReadOnly,PixelFormat.Format32bppArgb);
            byte[] raw=new byte[Side*Side*4];
            Marshal.Copy(bits.Scan0,raw,0,raw.Length);
            sheet.UnlockBits(bits);
            Array.Copy(widths,0,raw,raw.Length-256,256);
            File.WriteAllBytes(file,raw);
        }
    }
}
