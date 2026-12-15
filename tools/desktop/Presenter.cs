// Windows system bridge, built with the inbox .NET Framework. One WPF
// FrameworkElement, no child controls. All geometry and actions come from Oil.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Text;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Automation.Peers;
using System.Windows.Automation.Provider;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Threading;
using Frame = System.Collections.Generic.Dictionary<string,object>;

sealed class Surface : FrameworkElement {
    readonly Process core = new Process();
    readonly JavaScriptSerializer json = new JavaScriptSerializer();
    readonly string path;
    readonly StreamWriter input;
    readonly StreamReader output;
    readonly DispatcherTimer timer = new DispatcherTimer();
    internal Frame frame;
    internal object[] nodes { get { return (object[])frame["nodes"]; } }
    internal object[] state { get { return (object[])frame["state"]; } }
    internal int focus { get { return (int)frame["focus"]; } }
    bool composing, stopped;
    double fraction;
    public Surface(string dir) {
        Focusable = true;
        FocusVisualStyle = null;
        Directory.CreateDirectory(dir);
        path = Path.Combine(dir,"workspace.json");
        core.StartInfo = new ProcessStartInfo {
            FileName = Path.ChangeExtension(System.Reflection.Assembly.GetExecutingAssembly().Location,null) + "Core.exe",
            UseShellExecute = false, RedirectStandardInput = true, RedirectStandardOutput = true, CreateNoWindow = true
        };
        core.Start();
        input = new StreamWriter(core.StandardInput.BaseStream,new UTF8Encoding(false));
        output = new StreamReader(core.StandardOutput.BaseStream,new UTF8Encoding(false));
        timer.Interval = TimeSpan.FromMilliseconds(100);
        timer.Tick += delegate {
            timer.Stop();
            object[] job = (object[])frame["service"];
            if (job.Length == 6) Send(16,(int)job[2],(int)job[3],(int)job[0],(int)job[5]);
        };
        if (File.Exists(path) && new FileInfo(path).Length<=32768) {
            try {
                var s = json.Deserialize<object[]>(File.ReadAllText(path));
                if (s.Length == 6 && s[5] is string && s[0] is int && s[1] is int && s[2] is int && s[3] is int && s[4] is int) {
                    Send(13,(int)s[0],(int)s[1],(int)s[2],(int)s[3],(string)s[5]);
                    Send(14,(int)s[4]);
                }
            } catch (ArgumentException) {} catch (InvalidOperationException) {}
        }
        Send(1,1240,800);
        SizeChanged += delegate { Send(1,(int)ActualWidth,(int)ActualHeight); };
        LostKeyboardFocus += delegate { composing = false; Send(15); };
        TextCompositionManager.AddPreviewTextInputStartHandler(this, Mark);
        TextCompositionManager.AddPreviewTextInputUpdateHandler(this, Mark);
    }
    internal void Stop() {
        if (stopped) return;
        stopped = true;
        timer.Stop();
        string temp = path+"."+Guid.NewGuid().ToString("N");
        try {
            File.WriteAllText(temp,json.Serialize(state),new UTF8Encoding(false));
            if (File.Exists(path)) File.Replace(temp,path,null);
            else File.Move(temp,path);
        } catch (IOException) { System.Media.SystemSounds.Beep.Play(); }
        catch (UnauthorizedAccessException) { System.Media.SystemSounds.Beep.Play(); }
        input.Close();
        if (!core.WaitForExit(3000)) core.Kill();
        core.Dispose();
    }
    internal void Send(int kind, int a=0, int b=0, int c=0, int d=0, string text="") {
        // WPF can deliver MouseLeave or lost focus after Closed.
        if (stopped) return;
        text = text.Replace("\r\n","\n").Replace('\r','\n');
        int n = Encoding.UTF8.GetByteCount(text);
        if (n>4096 || text.Contains("\0")) { System.Media.SystemSounds.Beep.Play(); return; }
        input.Write(String.Format(CultureInfo.InvariantCulture,"{0} {1} {2} {3} {4} {5}\n",
            kind,Math.Max(0,a),Math.Max(0,b),Math.Max(0,c),Math.Max(0,d),n));
        input.Write(text);
        input.Flush();
        int before = frame==null ? 0 : focus;
        var next = (Frame)json.DeserializeObject(output.ReadLine());
        if (kind==17 && next.ContainsKey("reuse")) return;
        frame = next;
        if (kind==17) {
            int shape = (int)frame["cursor"];
            Cursor = shape==3 ? Cursors.SizeWE : shape==2 ? Cursors.IBeam : shape==1 ? Cursors.Hand : Cursors.Arrow;
        }
        if ((int)frame["version"]!=1) throw new InvalidDataException("Desktop frame version");
        string copy = (string)frame["copy"];
        if (copy.Length>0) {
            try { Clipboard.SetText(copy); } catch (System.Runtime.InteropServices.ExternalException) { System.Media.SystemSounds.Beep.Play(); }
        }
        if (((object[])frame["service"]).Length>0 && !timer.IsEnabled) timer.Start();
        InvalidateVisual();
        var peer = UIElementAutomationPeer.FromElement(this) as Tree;
        if (peer!=null) peer.Refresh(before);
    }
    static SolidColorBrush Brush(object value, int opacity=255) {
        int rgb = (int)value;
        var b = new SolidColorBrush(Color.FromArgb((byte)opacity,(byte)(rgb>>16),(byte)(rgb>>8),(byte)rgb));
        b.Freeze(); return b;
    }
    internal static Rect Bounds(object[] a,int i) {
        return new Rect((int)a[i],(int)a[i+1],(int)a[i+2],(int)a[i+3]);
    }
    static readonly Typeface[] fonts = {
        new Typeface("Segoe UI"), new Typeface("Segoe UI Semibold"),
        new Typeface("Consolas"), new Typeface(new FontFamily("Consolas"),FontStyles.Normal,FontWeights.Bold,FontStretches.Normal)
    };
    protected override void OnRender(DrawingContext dc) {
        if (frame!=null) Paint(dc,VisualTreeHelper.GetDpi(this).PixelsPerDip);
    }
    internal void Paint(DrawingContext dc,double dpi) {
        foreach (object[] op in (object[])frame["ops"]) {
            int type = (int)op[0];
            if (type==3) { dc.Pop(); continue; }
            Rect r = Bounds(op,1);
            if (type==2) { dc.PushClip(new RectangleGeometry(r)); continue; }
            if (type==4) {
                var g = Geometry.Parse((string)op[9]);
                var outline = g.Clone();
                outline.Transform = new MatrixTransform(r.Width/(int)op[5],0,0,r.Height/(int)op[6],r.X,r.Y);
                var ink = Brush(op[8]);
                int width = (int)op[7];
                var pen = width==0 ? null : new Pen(ink,width/10.0) {
                    LineJoin=PenLineJoin.Round, StartLineCap=PenLineCap.Round, EndLineCap=PenLineCap.Round
                };
                dc.DrawGeometry(pen==null ? ink : null,pen,outline);
            } else if (type==0) {
                dc.DrawRoundedRectangle(Brush(op[6],op.Length==8 ? (int)op[7] : 255),null,r,(int)op[5],(int)op[5]);
            } else {
                int style = (int)op[6];
                var size = (int)op[5];
                var text = new FormattedText((string)op[8],CultureInfo.CurrentUICulture,FlowDirection.LeftToRight,
                    fonts[style & 3],size,Brush(op[7]),dpi);
                dc.PushClip(new RectangleGeometry(r));
                double tw = text.WidthIncludingTrailingWhitespace;
                double dx = (style & 4)!=0 ? (r.Width-tw)/2 : (style & 8)!=0 ? r.Width-tw : 0;
                if ((style & 16)!=0) dc.PushTransform(new ScaleTransform(tw>0 ? r.Width/tw : 1,1,r.X,r.Y));
                else if ((style & 2)!=0) {
                    var em = new FormattedText("M",CultureInfo.InvariantCulture,FlowDirection.LeftToRight,
                        fonts[style & 3],size,Brushes.White,dpi);
                    dc.PushTransform(new ScaleTransform(8/em.Width,1,r.X,r.Y));
                }
                dc.DrawText(text,new Point(r.X+Math.Max(dx,0),r.Y+2));
                if ((style & 18)!=0) dc.Pop();
                dc.Pop();
            }
        }
    }
    static int Mods() {
        var m = Keyboard.Modifiers;
        return ((m & ModifierKeys.Shift)!=0 ? 1:0) | ((m & ModifierKeys.Control)!=0 ? 2:0) | ((m & ModifierKeys.Alt)!=0 ? 4:0);
    }
    internal void Pointer(Point position,int kind,int mods) {
        Send(kind,(int)position.X,(int)position.Y,mods);
    }
    void PointEvent(MouseEventArgs e,int kind) {
        Pointer(e.GetPosition(this),kind,Mods()); e.Handled = true;
    }
    protected override void OnMouseDown(MouseButtonEventArgs e) {
        Focus();
        if (e.ChangedButton==MouseButton.Left) { CaptureMouse(); PointEvent(e,2); }
        if (e.ChangedButton==MouseButton.Right) PointEvent(e,9);
    }
    protected override void OnMouseMove(MouseEventArgs e) {
        if (IsMouseCaptured) PointEvent(e,3);
        else {
            Point p=e.GetPosition(this);
            Send(17,(int)p.X,(int)p.Y,0,1);
        }
    }
    protected override void OnMouseLeave(MouseEventArgs e) {
        if (!IsMouseCaptured) Send(17,0,0,1,1);
    }
    protected override void OnMouseUp(MouseButtonEventArgs e) {
        if (e.ChangedButton==MouseButton.Left && IsMouseCaptured) { PointEvent(e,4); ReleaseMouseCapture(); }
    }
    protected override void OnLostMouseCapture(MouseEventArgs e) { Send(15); }
    protected override void OnMouseWheel(MouseWheelEventArgs e) {
        Point p = e.GetPosition(this);
        fraction += e.Delta * 0.4;
        int dy = (int)fraction; fraction -= dy;
        if (dy!=0) Send(5,(int)p.X,(int)p.Y,dy<0 ? 1:0,Math.Abs(dy));
        e.Handled = true;
    }
    internal bool KeyCode(int key,int m) {
        if (key==32) {
            foreach (object[] node in nodes) {
                if ((int)node[0]==focus && (int)node[1]!=2) { Send(6,key,m); return true; }
            }
        }
        if (key==86 && (m & 6)==2) {
            try { if (Clipboard.ContainsText()) Send(7,0,0,0,0,Clipboard.GetText()); }
            catch (System.Runtime.InteropServices.ExternalException) { System.Media.SystemSounds.Beep.Play(); }
            return true;
        }
        if (key==8 || key==9 || key==13 || key==27 || key==46 || (key>=33 && key<=40) ||
            (key>=48 && key<=90 && (m & 6)==2)) { Send(6,key,m); return true; }
        return false;
    }
    protected override void OnPreviewKeyDown(KeyEventArgs e) {
        if (composing || e.Key==Key.ImeProcessed || e.Key==Key.DeadCharProcessed) return;
        int key = KeyInterop.VirtualKeyFromKey(e.Key==Key.System ? e.SystemKey : e.Key);
        if (KeyCode(key,Mods())) e.Handled = true;
    }
    void Mark(object sender, TextCompositionEventArgs e) {
        string text = e.TextComposition.CompositionText;
        composing = !String.IsNullOrEmpty(text);
        if (composing) Send(8,0,0,0,0,text);
    }
    protected override void OnTextInput(TextCompositionEventArgs e) {
        composing = false;
        if (!String.IsNullOrEmpty(e.Text) && e.Text[0]>=32) Send(7,0,0,0,0,e.Text);
        else Send(8);
        e.Handled = true;
    }
    protected override AutomationPeer OnCreateAutomationPeer() { return new Tree(this); }
    [STAThread] public static int Main() {
        try {
            string dir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Crude","Shoal");
#if CRUDE_DESKTOP_TEST
            dir = Environment.GetEnvironmentVariable("CRUDE_TEST_DIR");
            if (String.IsNullOrEmpty(dir)) return 2;
#endif
            var app = new Application();
#if CRUDE_DESKTOP_TEST
            app.DispatcherUnhandledException += delegate(object sender,DispatcherUnhandledExceptionEventArgs e) {
                File.WriteAllText(Path.Combine(dir,"failure.txt"),e.Exception.ToString());
            };
#endif
            var surface = new Surface(dir);
            var w = new Window { Content=surface, Width=1256,Height=840,MinWidth=440,MinHeight=488,Title="Shoal" };
            w.ContentRendered += delegate {
                surface.Focus();
#if CRUDE_DESKTOP_TEST
                Validation.Run(surface,w,dir);
#endif
            };
            w.Closed += delegate { surface.Stop(); };
            return app.Run(w);
        } catch (Exception ex) {
            Console.Error.WriteLine(ex);
#if CRUDE_DESKTOP_TEST
            File.WriteAllText(Path.Combine(Environment.GetEnvironmentVariable("CRUDE_TEST_DIR"),"failure.txt"),ex.ToString());
#else
            MessageBox.Show(ex.Message,"Shoal");
#endif
            return 1;
        }
    }
}

// Virtual automation peers are projections of the Oil nodes, never controls.
sealed class Tree : FrameworkElementAutomationPeer {
    readonly Surface surface;
    Dictionary<int,Leaf> items = new Dictionary<int,Leaf>();
    public Tree(Surface owner) : base(owner) { surface=owner; }
    protected override string GetClassNameCore() { return "CrudeSurface"; }
    protected override string GetNameCore() { return "Workspace"; }
    protected override AutomationControlType GetAutomationControlTypeCore() { return AutomationControlType.Pane; }
    protected override List<AutomationPeer> GetChildrenCore() {
        var result = new List<AutomationPeer>();
        var next = new Dictionary<int,Leaf>();
        foreach (object[] row in surface.nodes) {
            int id=(int)row[0]; Leaf leaf;
            if (!items.TryGetValue(id,out leaf)) leaf = new Leaf(surface);
            leaf.row=row; leaf.generation=(int)surface.frame["generation"];
            next[id]=leaf; result.Add(leaf);
        }
        items=next;
        return result;
    }
    internal void Refresh(int before) {
        // Virtualized rows may disappear and return with new generations.
        ResetChildrenCache();
        InvalidatePeer();
        Leaf leaf;
        if (before!=surface.focus && items.TryGetValue(surface.focus,out leaf) && ListenerExists(AutomationEvents.AutomationFocusChanged))
            leaf.RaiseAutomationEvent(AutomationEvents.AutomationFocusChanged);
    }
}
sealed class Leaf : FrameworkElementAutomationPeer, IInvokeProvider, IValueProvider {
    readonly Surface surface;
    internal object[] row;
    internal int generation;
    int Id { get { return (int)row[0]; } }
    int Role { get { return (int)row[1]; } }
    public Leaf(Surface owner) : base(owner) { surface=owner; }
    protected override List<AutomationPeer> GetChildrenCore() { return null; }
    protected override string GetClassNameCore() { return "CrudeNode"; }
    protected override string GetAutomationIdCore() { return Id.ToString(CultureInfo.InvariantCulture); }
    protected override string GetNameCore() { return (string)row[7]; }
    protected override bool IsEnabledCore() { return ((int)row[6] & 1)==0; }
    protected override bool HasKeyboardFocusCore() { return surface.IsKeyboardFocused && surface.focus==Id; }
    protected override bool IsKeyboardFocusableCore() { return IsEnabledCore(); }
    protected override void SetFocusCore() { surface.Focus(); surface.Send(10,Id,generation,1); }
    protected override Rect GetBoundingRectangleCore() {
        var r = Surface.Bounds(row,2);
        return new Rect(surface.PointToScreen(r.TopLeft),surface.PointToScreen(r.BottomRight));
    }
    protected override AutomationControlType GetAutomationControlTypeCore() {
        switch(Role) {
            case 2: return AutomationControlType.Edit;
            case 3: return AutomationControlType.ListItem;
            case 4: return AutomationControlType.Document;
            case 5: return AutomationControlType.Thumb;
            case 6: return AutomationControlType.TabItem;
            default: return AutomationControlType.Button;
        }
    }
    protected override string GetItemStatusCore() { return ((int)row[6]&2)!=0 ? "Selected" : ""; }
    public override object GetPattern(PatternInterface pattern) {
        if (pattern==PatternInterface.Invoke) return this;
        if (pattern==PatternInterface.Value && (Role==2 || Role==4)) return this;
        return null;
    }
    public void Invoke() { if (IsEnabledCore()) surface.Send(10,Id,generation); }
    public string Value { get { return (string)row[8]; } }
    public bool IsReadOnly { get { return Role!=2 || !IsEnabledCore(); } }
    public void SetValue(string value) {
        if (IsReadOnly) throw new InvalidOperationException();
        surface.Send(10,Id,generation,2,0,value);
        if ((int)surface.frame["accepted"]==0) throw new ArgumentException("Rejected desktop edit");
    }
}
