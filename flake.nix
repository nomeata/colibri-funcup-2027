{
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";

  outputs =
    { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];
      forAllSystems = nixpkgs.lib.genAttrs systems;
    in
    {
      devShells = forAllSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          python = pkgs.python3.withPackages (ps: [
            ps.ipython
            ps.pandas
            ps.folium
            #       ps.shapely
            #       ps.geopy
            ps.geographiclib
            ps.snakeviz
            ps.jinja2
            ps.numpy
            # ( ps.buildPythonPackage rec {
            #   pname = "pyopenair";
            #   version = "1.2.0"; # 1.2.0 needs shapely-2
            #   propagatedBuildInputs = [ ps.shapely ];
            #   pyproject = true;
            #   build-system = [ ps.setuptools ];
            #   src = ps.fetchPypi {
            #     inherit pname version;
            #     sha256 = "sha256-4GRTxuBx5G3GkKJjq8kysv+powan1MglKsBsIMYeg90=";
            #   };
            #   doCheck = false;
            # })
          ]);
        in
        {
          default = pkgs.mkShell {
            packages = [
              python
              pkgs.nixfmt
              pkgs.gdal
              pkgs.gpsbabel
            ];
            shellHook = ''
              export PYTHONPATH="$PWD/src''${PYTHONPATH:+:$PYTHONPATH}"
            '';
          };
        }
      );

      formatter = forAllSystems (system: nixpkgs.legacyPackages.${system}.nixfmt);
    };
}
