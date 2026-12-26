using DungeonAtlas.Catalog;
using DungeonAtlas.Combat;
using DungeonAtlas.Reader;
using DungeonAtlas.Search;
using GFramework.Core.Abstractions.Architectures;
using GFramework.Core.Architectures;
using Microsoft.Extensions.DependencyInjection;

namespace DungeonAtlas;

internal sealed class CatalogModule(AtlasCatalog catalog) : IArchitectureModule
{
    public void ConfigureServices(IServiceCollection services)
    {
        services.AddSingleton(catalog);
        services.AddSingleton(provider => new AtlasSearch(provider.GetRequiredService<AtlasCatalog>().Entries));
    }
}

internal sealed class CombatModule(CombatCatalog combat) : IArchitectureModule
{
    public void ConfigureServices(IServiceCollection services) => services.AddSingleton(combat);
}

internal sealed class ReaderModule(string path) : IArchitectureModule
{
    public void ConfigureServices(IServiceCollection services) => services.AddSingleton(_ => new ReaderStore(path));
}

// One architecture per scene. The store and catalog have no dependency on the engine.
internal sealed class AtlasArchitecture(AtlasCatalog catalog, CombatCatalog combat, string readerPath) : Architecture
{
    protected override void ConfigureServices(IServiceCollection services)
    {
        services.AddModule(new CatalogModule(catalog));
        services.AddModule(new CombatModule(combat));
        services.AddModule(new ReaderModule(readerPath));
    }

    public T Resolve<T>() where T : notnull => Services.GetRequiredService<T>();
}
