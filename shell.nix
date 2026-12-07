{ pkgs ? (builtins.getFlake "path:${toString ./.}").inputs.nixpkgs.legacyPackages.${builtins.currentSystem} }:

pkgs.mkShell {
  packages = with pkgs; [
    uv
    python312
    prusa-slicer
    # The vision-judge montage is a PNG, and the SVG that partcraft.render writes needs a
    # rasteriser to become one. resvg is the smallest one that draws our strokes.
    resvg
    # resvg ships its own text shaper and does not read fontconfig, so the measurement panel
    # would rasterise as blank rectangles without a font handed to it explicitly.
    dejavu_fonts
  ];

  # CadQuery's PyPI OCP wheel is a manylinux binary. nix-ld handles its basic
  # runtime libraries, but not OpenGL/X11. Keep this environment local to the
  # repository instead of adding graphical libraries to the system profile.
  shellHook = ''
    export PARTCRAFT_FONT_DIR="${pkgs.dejavu_fonts}/share/fonts"
    export PARTCRAFT_FONT_FAMILY="DejaVu Sans"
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
