namespace DungeonAtlas;

public partial class AtlasBridge
{
    public string LoadReader() => Reader.Load();
    public bool SaveReader(string json) => Reader.Save(json);
    public bool ReaderReadOnly() => Reader.IsReadOnly;
    public string ReaderNotice() => Reader.Notice;
}
