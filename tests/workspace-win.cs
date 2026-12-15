using System;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Automation.Peers;
using System.Windows.Automation.Provider;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;

static class Validation {
    static void Check(bool value,string label) { if (!value) throw new Exception("Failed " + label); }
    public static void Run(Surface v,Window w,string dir) {
        string draft = "hello \U0001F469\U0001F3FE\u200D\U0001F4BB";
        if ((string)v.state[5]!="") {
            Check((int)v.state[0]==294 && (string)v.state[5]==draft,"restore");
            File.WriteAllText(Path.Combine(dir,"restored.txt"),"Verified draft and splitter restore");
            w.Close(); return;
        }
        Check(VisualTreeHelper.GetChildrenCount(v)==0,"single surface");
        var peer = UIElementAutomationPeer.CreatePeerForElement(v);
        var nodes = peer.GetChildren();
        Check(nodes.Count>10 && nodes.Any(p=>p.GetName()=="Message"),"UIA nodes");
        v.Send(17,254,200,0,1);
        v.Send(17,254,210,0,1);
        Check(v.Cursor==Cursors.SizeWE && v.focus==3,"splitter cursor");
        v.Pointer(new Point(254,200),2,0); v.Pointer(new Point(294,200),3,0); v.Pointer(new Point(294,200),4,0);
        Check((int)v.state[0]==294,"splitter");
        w.Width=680; w.UpdateLayout();
        Check((int)v.frame["width"]<710,"resize");
        w.Width=1256; w.UpdateLayout();
        v.Send(2,390,(int)v.ActualHeight-120); v.Send(4,390,(int)v.ActualHeight-120);
        v.KeyCode(75,2);
        Check((int)v.frame["modal"]==1,"shortcut");
        v.RaiseEvent(new KeyEventArgs(Keyboard.PrimaryDevice,PresentationSource.FromVisual(v),0,Key.Escape) {
            RoutedEvent=Keyboard.PreviewKeyDownEvent });
        Check(v.focus==3,"focus restore");
        v.KeyCode(9,0); Check(v.focus!=3,"tab");
        ((IInvokeProvider)peer.GetChildren().First(p=>p.GetName()=="Message")).Invoke();
        Check(v.focus==3,"UIA invoke");
        var editable = (IValueProvider)peer.GetChildren().First(p=>p.GetName()=="Message");
        editable.SetValue("draft"); Check((string)v.state[5]=="draft","UIA value");
        editable.SetValue("a\rb\r\nc\nd\ne");
        int y = (int)v.frame["height"] - 110;
        object[] scroll = (object[])v.frame["scroll"];
        Check((int)scroll[3]==2,"multiline draft");
        v.Send(5,400,y,0,40);
        object[] inner = (object[])v.frame["scroll"];
        Check((int)inner[3]==0 && (int)inner[1]==(int)scroll[1],"inner scroll");
        v.Send(5,400,y,0,40);
        Check((int)v.frame["follow"]==0,"outer scroll at boundary");
        v.Send(5,400,300,1,40);
        Check((int)v.frame["follow"]==1,"return to end");
        editable.SetValue("");
        v.Send(8,0,0,0,0,"\u8A66");
        Check((string)v.frame["preedit"]=="\u8A66","composition");
        var composition = new TextComposition(InputManager.Current,v,draft);
        v.RaiseEvent(new TextCompositionEventArgs(Keyboard.PrimaryDevice,composition) { RoutedEvent=TextCompositionManager.TextInputEvent });
        Check((string)v.state[5]==draft,"commit");
        v.Send(1,1120,620);
        v.Send(5,460,340,0,80); Check((int)v.frame["follow"]==0,"scroll");
        File.WriteAllText(Path.Combine(dir,"frame.json"),new System.Web.Script.Serialization.JavaScriptSerializer().Serialize(v.frame));
        foreach(int dpi in new[]{96,120,144,192}) {
            var visual = new DrawingVisual();
            using (var dc=visual.RenderOpen()) v.Paint(dc,dpi/96.0);
            var bmp = new RenderTargetBitmap(1120*dpi/96,620*dpi/96,dpi,dpi,PixelFormats.Pbgra32);
            bmp.Render(visual);
            var png = new PngBitmapEncoder();
            png.Frames.Add(BitmapFrame.Create(bmp));
            using (var stream=File.Create(Path.Combine(dir,"windows-"+dpi+".png"))) {
                png.Save(stream); Check(stream.Length>10000,"render");
            }
        }
        v.Send(5,460,340,1,80);
        v.Send(10,3,(int)v.frame["generation"],2,0,"Share this route with the field team.");
        v.Send(1,1320,840);
        File.WriteAllText(Path.Combine(dir,"wide.json"),new System.Web.Script.Serialization.JavaScriptSerializer().Serialize(v.frame));
        var wide = new DrawingVisual();
        using (var dc=wide.RenderOpen()) v.Paint(dc,2);
        var target = new RenderTargetBitmap(2640,1680,192,192,PixelFormats.Pbgra32);
        target.Render(wide);
        var image = new PngBitmapEncoder();
        image.Frames.Add(BitmapFrame.Create(target));
        using (var stream=File.Create(Path.Combine(dir,"wide.png"))) image.Save(stream);
        v.Send(10,3,(int)v.frame["generation"],2,0,draft);
        File.WriteAllText(Path.Combine(dir,"memory.txt"),"Windows host peak working set through five renders " +
            System.Diagnostics.Process.GetCurrentProcess().PeakWorkingSet64 + " bytes");
        w.Close();
    }
}
