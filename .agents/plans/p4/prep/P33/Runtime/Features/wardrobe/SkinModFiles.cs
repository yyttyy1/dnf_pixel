using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace DnfPixel.Adventure
{
    internal static class SkinModFiles
    {
        static readonly FileAttributes Forbidden = FileAttributes.ReparsePoint | FileAttributes.Device;

        // Check every existing ancestor, including Mods, Skins and settings. Never enumerate recursively.
        internal static bool DirectoryPresent(string path)
        {
            string root = Path.GetPathRoot(path);
            if (string.IsNullOrEmpty(root) || root.StartsWith(@"\\", StringComparison.Ordinal) ||
                new DriveInfo(root).DriveType == DriveType.Network) throw new IOException();
            string current = root;
            foreach (string part in path.Substring(root.Length).Split(Path.DirectorySeparatorChar))
            {
                if (part.Length == 0) continue;
                current = Path.Combine(current, part);
                try { RequireType(current, true); }
                catch (FileNotFoundException) { return false; }
                catch (DirectoryNotFoundException) { return false; }
            }
            return true;
        }

        internal static void RequireType(string path, bool directory)
        {
            var flags = File.GetAttributes(path);
            if ((flags & Forbidden) != 0 || ((flags & FileAttributes.Directory) != 0) != directory)
                throw new InvalidDataException("请仅放入普通文件或目录，不能使用链接。");
        }

        // NTFS hard links do not set ReparsePoint. Check the opened file on the Windows target.
        [StructLayout(LayoutKind.Explicit, Size = 52)]
        struct FileInfoWin { [FieldOffset(40)] internal uint Links; }

        [DllImport("kernel32.dll")]
        static extern bool GetFileInformationByHandle(SafeFileHandle handle, out FileInfoWin info);

        internal static byte[] Read(string path, int limit)
        {
            RequireType(path, false);
            using (var f = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                if (Path.DirectorySeparatorChar == '\\' &&
                    (!GetFileInformationByHandle(f.SafeFileHandle, out var info) || info.Links != 1))
                    throw new InvalidDataException("无法确认是独立文件，请勿使用硬链接。");
                if (f.Length > limit) throw new InvalidDataException("文件或总容量超过上限。");
                var data = new byte[(int)f.Length];
                for (int done = 0; done < data.Length;)
                {
                    int got = f.Read(data, done, data.Length - done);
                    if (got == 0) throw new EndOfStreamException();
                    done += got;
                }
                if (f.ReadByte() != -1) throw new IOException();
                return data;
            }
        }

        internal sealed class Scan
        {
            // A malformed pack must also spend its scan budget, including aborts during inflation.
            int pngBudget = 16 << 20, rgbaBudget = 32 << 20, images = 256;

            internal SkinModPack Load(string directory, string id)
            {
                RequireType(directory, true);
                var files = new HashSet<string>(StringComparer.Ordinal);
                var unique = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                foreach (string path in Directory.EnumerateFileSystemEntries(directory))
                {
                    string file = Path.GetFileName(path);
                    if (files.Count >= SkinModManifest.MaxPatches + 1 || !unique.Add(file))
                        throw new InvalidDataException("文件过多或文件名重复。");
                    RequireType(path, false);
                    files.Add(file);
                }
                if (!files.Remove("skin.json")) throw new InvalidDataException("缺少 skin.json。");
                var loaded = new Dictionary<string, SkinModPng>(StringComparer.Ordinal);
                int remaining = 4 << 20;
                var pack = SkinModManifest.Parse(Read(Path.Combine(directory, "skin.json"), 32 << 10), id, file =>
                {
                    if (loaded.TryGetValue(file, out var image)) return image;
                    if (!files.Remove(file)) throw new InvalidDataException("缺少声明的 PNG。");
                    if (--images < 0) throw new InvalidDataException("全部皮肤最多 256 张 PNG。");
                    byte[] png = Read(Path.Combine(directory, file), Math.Min(1 << 20, Math.Min(remaining, pngBudget)));
                    remaining -= png.Length;
                    pngBudget -= png.Length;
                    image = new SkinModPng(png, size =>
                    {
                        if (size > rgbaBudget) throw new InvalidDataException("全部皮肤解码后超出 32 MiB。");
                        rgbaBudget -= size;
                    });
                    loaded.Add(file, image);
                    return image;
                });
                if (files.Count != 0) throw new InvalidDataException("含未声明或不支持的文件。");
                return pack;
            }
        }
    }
}
