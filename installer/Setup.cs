using System;
using System.IO;
using System.Diagnostics;
using System.Reflection;
using System.Windows.Forms;
using System.Security.Cryptography;
[assembly:AssemblyVersion("0.1.0.2")]
class Setup {
 static void Extract(string root){
  string dir=Path.Combine(root,"Mod");
  Directory.CreateDirectory(dir);
  if((File.GetAttributes(dir)&FileAttributes.ReparsePoint)!=0)throw new IOException(dir);
  var a=Assembly.GetExecutingAssembly();
  foreach(string n in a.GetManifestResourceNames()){
   string f=Path.Combine(dir,n);
   using(var data=a.GetManifestResourceStream(n))
   using(var hash=SHA256.Create()){
    if(!File.Exists(f)){
     using(var w=new FileStream(f,FileMode.CreateNew,FileAccess.Write))data.CopyTo(w);
     data.Position=0;
    }
    using(var read=File.OpenRead(f))
     if(BitConverter.ToString(hash.ComputeHash(data))!=BitConverter.ToString(hash.ComputeHash(read)))
      throw new IOException("Modified file / 文件已变更 "+f);
   }
  }
  Environment.CurrentDirectory=root;
 }
 [STAThread] static int Main(string[] args){
  try{
   Console.WriteLine("Longshot Duo | 0.1.0-preview.2 | Git + Python 3.12 x64 + Builder tools + llvm-mingw + CPM + .nup");
   if(args.Length>0){
    if(args.Length!=2||args[0]!="--extract"||Directory.Exists(args[1]))return 2;
    Extract(Path.GetFullPath(args[1]));return 0;
   }
   Application.EnableVisualStyles();
   string root;
   using(var d=new FolderBrowserDialog{Description="Choose a trusted local folder / 选择自己的本地目录，预留 60 GiB。再次启动选择同一目录。"}){
    if(d.ShowDialog()!=DialogResult.OK)return 1;
    root=Path.Combine(d.SelectedPath,"LongshotDuo-P2");
   }
   if(Directory.Exists(root)&&((File.GetAttributes(root)&FileAttributes.ReparsePoint)!=0||!File.Exists(Path.Combine(root,"Mod","SHA256SUMS"))))throw new IOException(root);
   Extract(root);
   Console.WriteLine(root);
   var info=new ProcessStartInfo("py.exe","-3.12 -I Mod/install.py"){UseShellExecute=false};
   Process p;
   try{p=Process.Start(info);}
   catch(System.ComponentModel.Win32Exception){info.FileName="python.exe";info.Arguments="-I Mod/install.py";p=Process.Start(info);}
   p.WaitForExit();
   if(p.ExitCode!=0)throw new Exception("Setup stopped / 安装或运行已停止");
   return 0;
  }catch(Exception e){Console.Error.WriteLine(e.Message);if(args.Length==0){Console.WriteLine("See Mod/README.md. Press Enter / 按回车退出");Console.ReadLine();}return 1;}
 }
}
