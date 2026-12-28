using System;
using System.Drawing;
using System.IO;
using System.Windows.Forms;
using System.Runtime.InteropServices;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

class RecordBook : Form {
    [DllImport("user32.dll")] static extern bool ReleaseCapture();
    [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h,int m,IntPtr w,IntPtr l);
    [DllImport("shell32.dll")] static extern int SetCurrentProcessExplicitAppUserModelID([MarshalAs(UnmanagedType.LPWStr)]string name);
    [DllImport("user32.dll")] static extern bool FlashWindow(IntPtr handle,bool invert);
    readonly WebView2 page = new WebView2();
    readonly string folder = AppDomain.CurrentDomain.BaseDirectory;
    readonly string url;
    bool exit, full;
    Rectangle normal;
    Button zoom;
    static Color dark = Color.FromArgb(36,39,41);
    Button ControlButton(string text, Action click, string label) {
        var b=new Button {Text=text,AccessibleName=label,Width=46,Dock=DockStyle.Right,FlatStyle=FlatStyle.Flat,
            ForeColor=Color.White,BackColor=dark,Font=new Font("Segoe UI",11)};
        b.FlatAppearance.BorderSize=0;
        b.FlatAppearance.MouseOverBackColor=label=="Hide to tray"?Color.Firebrick:Color.FromArgb(67,72,75);
        b.Click+=(s,e)=>click();return b;
    }
    void Maximize() {
        if(!full){ normal=Bounds; Bounds=Screen.FromControl(this).WorkingArea; }
        else Bounds=normal;
        full=!full; zoom.Text=full?"❐":"□";
    }
    void RestoreBook() {
        if(!Visible)Show();
        if(WindowState==FormWindowState.Minimized)WindowState=FormWindowState.Normal;
        Activate(); page.Focus(); if(!ContainsFocus)FlashWindow(Handle,true);
    }
    RecordBook(string address) {
        url=address; Text="Record Book"; Icon=new Icon(Path.Combine(folder,"office.ico"));
        FormBorderStyle=FormBorderStyle.None; StartPosition=FormStartPosition.CenterScreen;
        var area=Screen.PrimaryScreen.WorkingArea;
        Size=new Size(Math.Min(1200,area.Width),Math.Min(800,area.Height));
        MinimumSize=new Size(560,380);BackColor=dark;Padding=new Padding(4);
        var bar=new Panel{Dock=DockStyle.Top,Height=37,BackColor=dark};
        bar.Paint+=(s,e)=>{
            var g=e.Graphics;g.SmoothingMode=System.Drawing.Drawing2D.SmoothingMode.AntiAlias;
            using(var b=new SolidBrush(Color.FromArgb(57,62,66))){
                g.FillEllipse(b,3,3,18,18);g.FillEllipse(b,193,3,18,18);
                g.FillRectangle(b,12,3,190,34);g.FillRectangle(b,3,12,208,25);
            }
            g.DrawIcon(Icon,new Rectangle(15,10,20,20));
            using(var f=new Font("Segoe UI",10,FontStyle.Bold))g.DrawString(Text,f,Brushes.White,42,11);
        };
        bar.DoubleClick+=(s,e)=>Maximize();
        bar.MouseDown+=(s,e)=>{
            if(e.Button!=MouseButtons.Left)return;
            if(e.Clicks>1)return;
            if(!full){ReleaseCapture();SendMessage(Handle,0xA1,(IntPtr)2,IntPtr.Zero);}
        };
        bar.Controls.Add(ControlButton("−",()=>WindowState=FormWindowState.Minimized,"Minimize"));
        zoom=ControlButton("□",Maximize,"Maximize or restore");bar.Controls.Add(zoom);
        bar.Controls.Add(ControlButton("×",()=>Hide(),"Hide to tray"));
        page.Dock=DockStyle.Fill;Controls.Add(page);Controls.Add(bar);
        FormClosing+=(s,e)=>{if(!exit && e.CloseReason==CloseReason.UserClosing){e.Cancel=true;Hide();}};
        Shown+=Start;
    }
    protected override void WndProc(ref Message m){
        // A title-bar close or Alt+F4 should keep this exact WebView alive.
        if(m.Msg==0x0010 && !exit){Hide();m.Result=IntPtr.Zero;return;}
        base.WndProc(ref m);
        if(m.Msg!=0x84 || full)return;
        Point p=PointToClient(Cursor.Position);
        bool l=p.X<4,r=p.X>=Width-4,t=p.Y<4,b=p.Y>=Height-4;
        if(l||r||t||b)m.Result=(IntPtr)(t?(l?13:r?14:12):b?(l?16:r?17:15):l?10:11);
    }
    async void Start(object sender,EventArgs args){
        var listener=new System.Threading.Thread(()=>{
            string cmd;
            while((cmd=Console.ReadLine())!=null && cmd!="EXIT"){
                if(cmd=="SHOW")BeginInvoke((Action)RestoreBook);
            }
            BeginInvoke((Action)(()=>{exit=true;Close();}));
        });listener.IsBackground=true;listener.Start();
        try{
            var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(folder,"..","WebViewProfile"));
            await page.EnsureCoreWebView2Async(env);
            var core=page.CoreWebView2;
            var origin=new Uri(url).GetLeftPart(UriPartial.Authority);
            core.Settings.AreDevToolsEnabled=false;
            core.Settings.IsWebMessageEnabled=false;
            core.NavigationStarting+=(s,e)=>{Uri dest;e.Cancel=!Uri.TryCreate(e.Uri,UriKind.Absolute,out dest)||dest.GetLeftPart(UriPartial.Authority)!=origin;};
            core.NewWindowRequested+=(s,e)=>{e.Handled=true;if(e.Uri.StartsWith(origin+"/",StringComparison.Ordinal))core.Navigate(e.Uri);};
            core.PermissionRequested+=(s,e)=>e.State=CoreWebView2PermissionState.Deny;
            core.Navigate(url);
        }catch(Exception ex){
            Console.Error.WriteLine(ex);exit=true;Environment.ExitCode=2;Close();
        }
    }
    [STAThread] static void Main(){
        SetCurrentProcessExplicitAppUserModelID("CollageOffice.Standalone.RecordBook");
        Application.EnableVisualStyles();
        string address=Console.ReadLine();
        if(address==null||!address.StartsWith("http://127.0.0.1:",StringComparison.Ordinal))return;
        Application.Run(new RecordBook(address));
    }
}
