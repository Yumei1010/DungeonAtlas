using Godot;
using System;
using System.Text;
using FileAccess = Godot.FileAccess;

namespace DungeonAtlas.Reader;

// Godot's Android picker returns a content URI. Do not convert that URI to a
// filesystem path or request global storage access. Only touch the selected file.
internal static class TransferFile
{
    private static readonly UTF8Encoding Utf8 = new(false, true);

    internal static string Read(string path, out string content)
    {
        content = "";
        using var file = FileAccess.Open(path, FileAccess.ModeFlags.Read);
        if (file is null) return "文件打开失败，请重新选择或用剪贴板导入。";
        ulong length = file.GetLength();
        if (length > ReaderTransfer.MaxBytes) return "文件超过 4 MiB，请选择图鉴备份。";
        if (length == 0) return "文件为空或长度未知，请先保存到本机后再导入。";
        byte[] bytes = file.GetBuffer((long)length);
        if ((ulong)bytes.Length != length) return "文件读取不完整，请重新选择。";
        try { content = Utf8.GetString(bytes); }
        catch (DecoderFallbackException) { return "请选择 UTF-8 编码的 JSON 文件。"; }
        return "";
    }

    internal static string Write(string path, string content)
    {
        if (string.IsNullOrEmpty(content)) return "备份为空，请重新导出。";
        if (!path.StartsWith("content://", StringComparison.Ordinal))
        {
            // Never overwrite reader.json (or any pre-existing file/symlink).
            if (FileAccess.FileExists(path) || DirAccess.DirExistsAbsolute(path))
                return "目标已存在，请使用新的文件名。";
        }
        else
        {
            // ACTION_CREATE_DOCUMENT normally provides an empty document.
            using var existing = FileAccess.Open(path, FileAccess.ModeFlags.Read);
            if (existing is not null && existing.GetLength() != 0)
                return "目标已有内容，请新建文件。";
        }
        byte[] bytes = Utf8.GetBytes(content);
        if (bytes.Length > ReaderTransfer.MaxBytes) return "备份超过 4 MiB。";
        using (var file = FileAccess.Open(path, FileAccess.ModeFlags.Write))
        {
            if (file is null) return "创建文件失败，请重新选择保存位置。";
            file.StoreBuffer(bytes);
            file.Flush();
            if (file.GetError() != Error.Ok) return "写入失败，请检查可用空间。";
        }
        return Read(path, out string actual) == "" && actual == content
            ? "" : "文件已尝试写入，回读校验失败。请换到本机目录再导出。";
    }
}
