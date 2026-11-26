{ pkgs ? (builtins.getFlake "path:${toString ./.}").inputs.nixpkgs.legacyPackages.${builtins.currentSystem} }:

pkgs.mkShell {
  packages = with pkgs; [
    uv
    python312
    prusa-slicer
  ];

  # CadQuery's PyPI OCP wheel is a manylinux binary. nix-ld handles its basic
  # runtime libraries, but not OpenGL/X11. Keep this environment local to the
  # repository instead of adding graphical libraries to the system profile.
  shellHook = ''
    export LD_LIBRARY_PATH="${pkgs.lib.makeLibraryPath (with pkgs; [
      libglvnd
      libx11
      libxext
      libxrender
      libxi
      libxrandr
      libxcursor
      libxfixes
      libxcb
    ])}''${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
  '';
}
