using UnityEditor;
using UnityEngine;

/// <summary>
/// 像素美术导入规范：Assets/Art/ 下的贴图统一按像素画处理：
/// Sprite 单图、Point 过滤、无压缩、无 Mipmap、PPU 32、FullRect 网格、Clamp。
/// </summary>
public class PixelArtTextureImporter : AssetPostprocessor
{
    private void OnPreprocessTexture()
    {
        if (assetPath.StartsWith("Assets/Resources/P4/"))
        {
            var atlas = (TextureImporter)assetImporter;
            atlas.textureType = TextureImporterType.Default;
            atlas.textureShape = TextureImporterShape.Texture2D;
            atlas.filterMode = FilterMode.Point;
            atlas.wrapMode = TextureWrapMode.Clamp;
            atlas.mipmapEnabled = false;
            atlas.npotScale = TextureImporterNPOTScale.None;
            atlas.maxTextureSize = 4096;
            atlas.textureCompression = TextureImporterCompression.Uncompressed;
            return;
        }
        if (!assetPath.StartsWith("Assets/Art/")) return;

        var importer = (TextureImporter)assetImporter;
        var settings = new TextureImporterSettings();
        importer.ReadTextureSettings(settings);

        settings.textureType = TextureImporterType.Sprite;
        settings.spriteMode = (int)SpriteImportMode.Single;
        settings.spritePixelsPerUnit = 32f;
        settings.spriteMeshType = SpriteMeshType.FullRect;
        settings.spriteExtrude = 0;
        settings.filterMode = FilterMode.Point;
        settings.mipmapEnabled = false;
        settings.alphaIsTransparency = true;
        settings.npotScale = TextureImporterNPOTScale.None;
        settings.wrapMode = TextureWrapMode.Clamp;
        importer.SetTextureSettings(settings);

        importer.textureCompression = TextureImporterCompression.Uncompressed;
        importer.maxTextureSize = 2048;
        importer.sRGBTexture = true;
    }
}
