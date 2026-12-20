{
  description = "Zendeus display font: a caps typeface generated from the Zendeus wordmark";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs = { self, nixpkgs }:
    let
      supportedSystems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forEachSupportedSystem = f: nixpkgs.lib.genAttrs supportedSystems (system: f {
        pkgs = import nixpkgs { inherit system; };
      });

      # Python with everything the build script imports.
      pythonFor = pkgs: pkgs.python3.withPackages (ps: with ps; [
        fonttools     # writes the OpenType tables and compiles the feature file
        skia-pathops  # boolean operations on outlines
        brotli        # WOFF2 compression
      ]);
    in
    {
      devShells = forEachSupportedSystem ({ pkgs }: {
        default = pkgs.mkShell {
          packages = [
            (pythonFor pkgs)
            pkgs.harfbuzz.dev # hb-shape, used by src/render.py and handy to debug shaping
            pkgs.librsvg      # rsvg-convert, to rasterise comparison SVGs
          ];
        };
      });

      packages = forEachSupportedSystem ({ pkgs }: {
        default = pkgs.stdenvNoCC.mkDerivation {
          pname = "zendeus-font";
          version = "0.1.0";
          src = self;
          nativeBuildInputs = [ (pythonFor pkgs) ];
          buildPhase = ''
            runHook preBuild
            python src/build.py
            runHook postBuild
          '';
          installPhase = ''
            runHook preInstall
            install -Dm644 dist/*.otf -t $out/share/fonts/opentype
            install -Dm644 dist/*.woff2 -t $out/share/fonts/woff2
            runHook postInstall
          '';
        };
      });
    };
}
