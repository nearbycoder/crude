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
        v.Send(2,254,200); v.Send(3,294,200); v.Send(4,294,200);
        Check((int)v.state[0]==294,"splitter");
        w.Width=680; w.UpdateLayout();
        Check((int)v.frame["width"]<710,"resize");
        w.Width=1256; w.UpdateLayout();
        v.Send(2,390,(int)v.ActualHeight-120); v.Send(4,390,(int)v.ActualHeight-120);
        v.KeyCode(75,2);
        Check((int)v.frame["modal"]==1,"shortcut");
        v.KeyCode(27,0); Check(v.focus==3,"focus restore");
        v.KeyCode(9,0); Check(v.focus!=3,"tab");
        ((IInvokeProvider)peer.GetChildren().First(p=>p.GetName()=="Message")).Invoke();
        Check(v.focus==3,"UIA invoke");
        v.Send(8,0,0,0,0,"\u8A66");
        Check((string)v.frame["preedit"]=="\u8A66","composition");
        var composition = new TextComposition(InputManager.Current,v,draft);
        v.RaiseEvent(new TextCompositionEventArgs(Keyboard.PrimaryDevice,composition) { RoutedEvent=TextCompositionManager.TextInputEvent });
        Check((string)v.state[5]==draft,"commit");
        v.Send(5,460,340,0,80); Check((int)v.frame["follow"]==0,"scroll");
        w.UpdateLayout();
        foreach(int dpi in new[]{96,120,144,192}) {
            var bmp = new RenderTargetBitmap((int)(v.ActualWidth*dpi/96),(int)(v.ActualHeight*dpi/96),dpi,dpi,PixelFormats.Pbgra32);
            bmp.Render(v);
            var png = new PngBitmapEncoder();
            png.Frames.Add(BitmapFrame.Create(bmp));
            using (var stream=File.Create(Path.Combine(dir,"windows-"+dpi+".png"))) {
                png.Save(stream); Check(stream.Length>10000,"render");
            }
        }
        w.Close();
    }
}
