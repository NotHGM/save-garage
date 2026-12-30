using System;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Diagnostics;
using System.Drawing;
using System.Windows.Forms;
using System.Threading;
using System.Security.Cryptography;
[assembly:System.Reflection.AssemblyTitle("Save-Pilot-Implemented")]
[assembly:System.Reflection.AssemblyProduct("Save-Pilot-Implemented")]
[assembly:System.Reflection.AssemblyCompany("Dimos11")]
[assembly:System.Reflection.AssemblyVersion("1.0.0.4")]
class Launcher {
 const string Name="save-pilot-implemented";
 static readonly string Root=AppDomain.CurrentDomain.BaseDirectory;
 static string Read(string url,CookieContainer cookies) {
  var r=(HttpWebRequest)WebRequest.Create(url);
  r.CookieContainer=cookies;r.Proxy=null;r.Timeout=15000;
  using(var response=r.GetResponse()) using(var reader=new StreamReader(response.GetResponseStream())) return reader.ReadToEnd();
 }
 [STAThread] static int Main(string[] args) {
  bool check=args.Length==1 && args[0]=="--check";
  Application.EnableVisualStyles();
  using(var proc=new Process()) using(var ready=new ManualResetEvent(false)){
   try {
    var listener=new TcpListener(IPAddress.Loopback,0);listener.Start();
    int port=((IPEndPoint)listener.LocalEndpoint).Port;listener.Stop();
    byte[] bytes=new byte[32];using(var rng=RandomNumberGenerator.Create())rng.GetBytes(bytes);
    string token=BitConverter.ToString(bytes).Replace("-","");
    string url="http://127.0.0.1:"+port+"/?sg_token="+token;
    var start=new ProcessStartInfo(Path.Combine(Root,@"python\python.exe"),"-B engine/main.py"){
     UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=Root,RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true};
    var env=start.EnvironmentVariables;
    env["SAVEGARAGE_DATA"]=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),Name);
    env["SAVEGARAGE_HOST"]="127.0.0.1";env["SAVEGARAGE_ALLOW"]="127.0.0.0/8";
    env["SAVEGARAGE_PORT"]=port.ToString();env["SAVEGARAGE_TOKEN"]=token;
    env["SAVEGARAGE_LIFELINE"]="stdin";env["SAVEGARAGE_NO_BROWSER"]="1";
    env["SAVEGARAGE_DESKTOP"]="0";env["PYTHONDONTWRITEBYTECODE"]="1";
    proc.StartInfo=start;
    proc.OutputDataReceived+=(s,e)=>{if(e.Data==Name+" ready")ready.Set();};
    proc.ErrorDataReceived+=(s,e)=>{};
    proc.Start();proc.BeginOutputReadLine();proc.BeginErrorReadLine();
    try {
     for(int i=0;!ready.WaitOne(100);i++) if(i>=450||proc.HasExited)throw new Exception("Editor failed to start. Extract the complete Windows ZIP and check the bundled Python files.");
     if(check){
      var cookies=new CookieContainer();
      if(!Read(url,cookies).Contains(Name))return 2;
      if(!Read("http://127.0.0.1:"+port+"/api/state",cookies).Contains("version"))return 3;
      return 0;
     }
     var form=new Form{Text=Name,ClientSize=new Size(440,168),StartPosition=FormStartPosition.CenterScreen,MaximizeBox=false,FormBorderStyle=FormBorderStyle.FixedDialog,Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath),BackColor=Color.FromArgb(21,39,55),ForeColor=Color.White,Font=new Font("Segoe UI",10)};
     form.Controls.Add(new Label{Text=Name,Left=20,Top=15,Width=400,Height=34,Font=new Font("Segoe UI",15,FontStyle.Bold)});
     form.Controls.Add(new Label{Text="The editor runs in your browser. Keep this window open until your export finishes. Close it to stop the editor.",Left=22,Top=54,Width=398,Height=54});
     var open=new Button{Text="Open editor",Left=22,Top=112,Width=154,Height=38,BackColor=Color.FromArgb(64,222,193),ForeColor=form.BackColor,FlatStyle=FlatStyle.Flat};
     open.Click+=(s,e)=>{try{Process.Start(new ProcessStartInfo(url){UseShellExecute=true});}catch{MessageBox.Show("Choose a default web browser and try again.",Name);}};
     form.Controls.Add(open);form.Shown+=(s,e)=>open.PerformClick();
     var clock=new System.Windows.Forms.Timer{Interval=1000};
     clock.Tick+=(s,e)=>{if(proc.HasExited){clock.Stop();form.Close();}};
     clock.Start();Application.Run(form);clock.Dispose();return 0;
    }finally{proc.StandardInput.Close();if(!proc.WaitForExit(6000))proc.Kill();}
   }catch(Exception e){if(!check)MessageBox.Show(e.Message,Name);return 1;}
  }
 }
}
