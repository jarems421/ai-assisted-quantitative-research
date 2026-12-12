using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.WinForms;

internal sealed class ForgeHall : Form
{
    const string Home = "http://127.0.0.1:8787/";
    static readonly string Bin = Application.StartupPath;
    readonly WebView2 surface = new WebView2();

    [DllImport("user32.dll")]
    static extern bool SetProcessDPIAware();

    [STAThread]
    static void Main()
    {
        SetProcessDPIAware();
        Application.EnableVisualStyles();
        Application.Run(new ForgeHall());
    }

    ForgeHall()
    {
        Text = "Forge Hall";
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        WindowState = FormWindowState.Maximized;
        BackColor = Color.FromArgb(10, 10, 21);
        surface.DefaultBackgroundColor = BackColor;
        surface.Dock = DockStyle.Fill;
        surface.CreationProperties = new CoreWebView2CreationProperties {
            UserDataFolder = Path.Combine(Bin, "profile")
        };
        Controls.Add(surface);
        Shown += OpenHall;
    }

    static void StartEngine()
    {
        var start = new ProcessStartInfo(File.ReadAllText(Path.Combine(Bin, "python.txt")).Trim(),
                                         "-m src.research.workstation.desktop --ensure");
        start.WorkingDirectory = Path.GetFullPath(Path.Combine(Bin, @"..\.."));
        start.UseShellExecute = false;
        start.CreateNoWindow = true;
        using (var check = Process.Start(start))
        {
            if (!check.WaitForExit(15000) || check.ExitCode != 0)
                throw new Exception("The local Forge Hall engine is unavailable.");
        }
    }

    async void OpenHall(object sender, EventArgs args)
    {
        try
        {
            await Task.WhenAll(Task.Run((Action)StartEngine), surface.EnsureCoreWebView2Async());
            if (IsDisposed) return;
            var web = surface.CoreWebView2;
            web.Settings.AreDevToolsEnabled = false;
            web.Settings.AreDefaultContextMenusEnabled = false;
            web.Settings.IsStatusBarEnabled = false;
            web.Settings.IsWebMessageEnabled = false;
            web.NewWindowRequested += (s, e) => e.Handled = true;
            web.NavigationStarting += (s, e) => e.Cancel = !e.Uri.StartsWith(Home, StringComparison.Ordinal);
            web.Navigate(Home);
        }
        catch (Exception error)
        {
            if (IsDisposed) return;
            MessageBox.Show(error.Message, Text);
            Close();
        }
    }
}
