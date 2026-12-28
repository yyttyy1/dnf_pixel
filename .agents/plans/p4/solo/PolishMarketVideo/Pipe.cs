// QA-only: append to Flow.cs. Keep Unity's bottom-up RGB bytes unchanged until export.
namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        sealed class Pipe : IDisposable
        {
            readonly System.Diagnostics.Process encoder;
            readonly Stream input;
            readonly StreamWriter samples;
            int index;
            bool disposed;

            public Pipe()
            {
                string exe = Environment.GetEnvironmentVariable("P4_FLOW_ENCODER");
                string folder = Path.GetFullPath(FolderFilm);
                if (string.IsNullOrEmpty(exe) || !Path.IsPathRooted(exe) || !File.Exists(exe))
                    throw new FileNotFoundException("Missing P4_FLOW_ENCODER", exe);
                if (!Directory.Exists(folder) || File.Exists(Path.Combine(folder, "frames.mkv")))
                    throw new IOException("Expected a fresh capture folder: " + folder);

                var start = new System.Diagnostics.ProcessStartInfo {
                    FileName = exe, WorkingDirectory = folder,
                    UseShellExecute = false, CreateNoWindow = true, RedirectStandardInput = true,
                    Arguments = "-hide_banner -loglevel error -nostdin -n -f rawvideo -pixel_format rgb24 " +
                        "-video_size 1280x720 -framerate 60 -i pipe:0 -map 0:v:0 -an -c:v libx264rgb " +
                        "-pix_fmt rgb24 -crf 0 -preset ultrafast -threads 3 -g 60 -fps_mode passthrough -f matroska frames.mkv"
                };
                samples = new StreamWriter(new FileStream(Path.Combine(folder, "pixels.tsv"),
                    FileMode.CreateNew, FileAccess.Write, FileShare.Read), new System.Text.UTF8Encoding(false));
                try
                {
                    encoder = System.Diagnostics.Process.Start(start);
                    input = encoder.StandardInput.BaseStream;
                }
                catch
                {
                    encoder?.Dispose();
                    samples.Dispose();
                    throw;
                }
            }

            public void Write(byte[] rgb, int offset, int length)
            {
                if (length != 1280 * 720 * 3) throw new InvalidDataException("Invalid RGB24 frame");
                input.Write(rgb, offset, length);
                if (index % 120 == 0)
                {
                    using (var sha = System.Security.Cryptography.SHA256.Create())
                    {
                        string hex = BitConverter.ToString(sha.ComputeHash(rgb, offset, length)).Replace("-", "").ToLowerInvariant();
                        samples.WriteLine(index.ToString(CultureInfo.InvariantCulture) + "\t" + hex);
                    }
                }
                ++index;
            }

            public void Dispose()
            {
                if (disposed) return;
                disposed = true;
                using (samples)
                using (encoder)
                {
                    input.Dispose(); // EOF flushes delayed frames and the Matroska trailer.
                    if (!encoder.WaitForExit(30000))
                    {
                        encoder.Kill();
                        throw new TimeoutException("Capture encoder did not finish");
                    }
                    if (encoder.ExitCode != 0 || index == 0)
                        throw new IOException("Capture encoder exit=" + encoder.ExitCode + " frames=" + index);
                }
            }
        }
    }
}
