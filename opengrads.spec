# RPM spec file for grads
# 
# NOTE: this package requires epel-release to be installed
# and powertools enabled but cannot be put in requirements since
# RPM tries to resolve all dependencies before installing anything
#
# Options:
# 1. specify __install_path to change default (/usr)
#
# 2. Specify module_dir to setup GrADS as a modulefile
#    and not a system-wide application (default: empty)
#
# 3. --with lats builds also the LATS extension (lats4d, set_lats ...),
#    off by default: the LATS library is "Copyright 1996, Regents of the
#    University of California. This software may not be distributed to
#    others without permission of the author", not compatible with the GPL.
#    Use the resulting RPM only internally.
#
# Build example:
# 
#     rpmbuild -ba opengrads.spec --define "__install_path /opt/grads" --define "module_dir /usr/share/Modules/modulefiles"
# 
# 20251120 Paolo Oliveri
#
%bcond_with lats

Name:           grads
Version:        2.2.5
Release:        34%{?dist}
Summary:        Tool for easy acces, manipulation, and visualization of data

Group:          Applications/Engineering
# gxeps is under the MIT, other programs are GPLv2
%if %{with lats}
# LATS library: UC Regents 1996, distribution only with permission
License:        GPLv2 and MIT and Redistributable only with permission (LATS)
%else
License:        GPLv2 and MIT
%endif
URL:            http://http://cola.gmu.edu/grads

# GrADS sources: tip of the branch named after the version (no tag per release).
# The tarball must be downloaded again at every release: spectool -g -f -R <spec>
Source0:        https://github.com/davidesacchetti/GrADS/archive/refs/heads/%{version}.tar.gz

BuildRequires:  gcc gcc-c++ gcc-gfortran automake autoconf libtool make which pcre2-devel
BuildRequires:  jasper-devel cairo-devel libwebp-devel
BuildRequires:  hdf-devel hdf5-devel netcdf-devel libxml2-devel udunits2-devel libdap-devel libtirpc-devel
BuildRequires:  readline-devel ncurses-devel libtirpc-devel
BuildRequires:  shapelib-devel gd-devel libtiff-devel libgeotiff-devel
BuildRequires:  zlib-devel libjpeg-devel libpng-devel
BuildRequires:  libXext-devel libXt-devel libXmu-devel libXaw-devel Xaw3d-devel libXft-devel
BuildRequires:  environment-modules
# Custom build packages
BuildRequires:  libXaw3dXft-devel libsx gadap g2clib-devel

Requires:  jasper-libs cairo
Requires:  hdf udunits2 hdf5 netcdf
Requires:  readline libtirpc libdap libaec proj harfbuzz graphite2
Requires:  libpng libgeotiff libtiff shapelib libwebp jbigkit-libs
Requires:  libXmu libXext libXpm libSM libICE libXft libxcb libXrender libXau
Requires:  environment-modules
# Custom build packages
Requires:  libXaw3dXft libsx gadap


%description
The Grid Analysis and Display System (GrADS) is a tool for fast and easy access, manipulation, analysis, and visualization of Earth science data. GrADS has two data models for handling both gridded and station data, and supports all of the standard data file formats. GrADS uses a 5-Dimensional data environment: the four conventional dimensions (longitude, latitude, vertical level, and time) plus an optional fifth dimension for grids that is generally implemented but designed to be used for ensembles. Analysis operations are executed via algebraic expressions, which are evaluated recursively so that expressions may be nested. A rich set of built-in functions are provided, but users may also add their own functions as external plug-ins that may be written in any programming language. GrADS has a programmable interface (scripting language) that allows for sophisticated analysis and display applications. GrADS can be run interactively or in batch mode.

%prep
%setup -q -n GrADS-%{version}

%build

autoreconf -fi

# Final directory prefix
%{!?__install_path: %define __install_path /usr }
%define _prefix %{__install_path}
%define _libdir %{_prefix}/lib

# Fix libtool issue given by compiler_flags variable
%define _hardened_ldflags -specs=/usr/lib/rpm/redhat/redhat-hardened-ld

# Fix loading global variables in GrADS functions
%global _general_options %{_general_options} -O1

# Configure
%configure --enable-opengrads --with-gadap --with-release=%{version}-%{release}

# Build process
make
rm -rf __dist_docs
mkdir __dist_docs
cp -a doc __dist_docs/html

%install
# Clean build root
rm -rf $RPM_BUILD_ROOT
# Install GrADS
make install DESTDIR=$RPM_BUILD_ROOT
# Install libraries
libtool --finish $RPM_BUILD_ROOT%{_libdir}
# Install header files
%{__install} -d -m755 $RPM_BUILD_ROOT%{_includedir}
%{__install} -p -m644 src/*.h src/*.inc $RPM_BUILD_ROOT%{_includedir}
# Creating data directory (/share)
%{__install} -d -m755 $RPM_BUILD_ROOT%{_datadir}/%{name}
# Populate files and tables into data directory
%{__install} -d -m755 $RPM_BUILD_ROOT%{_datadir}/%{name}/tables
find data -type f -exec install -p -m644 "{}" $RPM_BUILD_ROOT%{_datadir}/%{name} \;
find data/tables -type f -exec install -p -m644 "{}" $RPM_BUILD_ROOT%{_datadir}/%{name}/tables \;
# Populate scripts directory
%{__install} -d -m755 $RPM_BUILD_ROOT%{_datadir}/%{name}/scripts
%{__install} -p -m644 scripts/* $RPM_BUILD_ROOT%{_datadir}/%{name}/scripts
# Populate datasets directory
%{__install} -d -m755 $RPM_BUILD_ROOT%{_datadir}/%{name}/datasets
%{__install} -p -m644 pytests/data/* $RPM_BUILD_ROOT%{_datadir}/%{name}/datasets
# Populate shapefiles directory
%{__install} -d -m755 $RPM_BUILD_ROOT%{_datadir}/%{name}/shapefiles
%{__install} -p -m644 shapefiles/* $RPM_BUILD_ROOT%{_datadir}/%{name}/shapefiles
# ARPAL utilities (tif2ctl: descrittori GrADS per i GeoTIFF)
%{__install} -p -m755 arpal/bin/tif2ctl $RPM_BUILD_ROOT%{_bindir}

# Remove obsolete .la files
rm -f %{buildroot}%{_libdir}/*.la

# Setting temporarily udpt target to build directory to make gex tests
cat udpt | sed -e "s|GRADSPREFIX|$RPM_BUILD_ROOT%{_prefix}|g" > $RPM_BUILD_ROOT%{_datadir}/%{name}/udpt

# Building OpenGrADS extensions
cd extensions
export GABDIR=$RPM_BUILD_ROOT%{_bindir}
export GAINC=$RPM_BUILD_ROOT%{_includedir}
export GADDIR=$RPM_BUILD_ROOT%{_datadir}/%{name}
export GADSET=$RPM_BUILD_ROOT%{_datadir}/%{name}/datasets
export GAUDPT=$RPM_BUILD_ROOT%{_datadir}/%{name}/udpt

# Patch for Fedora, it does set environment variables and gex do not compile, so clean them
unset CFLAGS
unset FFLAGS
unset CPPFLAGS
unset LDFLAGS

gmake %{?with_lats:WITH_LATS=1}
cd -

# Building ARPAL extensions
cd arpal
gmake
cd -

# Reset udpt file to final target
cat udpt | sed -e 's|GRADSPREFIX|%{_prefix}|g' > $RPM_BUILD_ROOT%{_datadir}/%{name}/udpt

# if module_dir is empty install in global mode
%{!?module_dir: %define module_dir %{nil} }

%if "%{module_dir}" != ""
    # Installing GrADS environment module
    %{__install} -d -m755 $RPM_BUILD_ROOT%{module_dir}/%{name}
    cat module_template.tcl | sed -e 's/GRADSVERSION/%{version}/g' | sed -e 's|GRADSPREFIX|%{_prefix}|g' > $RPM_BUILD_ROOT/usr/share/Modules/modulefiles/%{name}/%{version}
%else
    # Installing grads.sh in /etc/profile.d
    %{__install} -d -m755 $RPM_BUILD_ROOT/etc/profile.d
    cat grads_template.sh | sed -e 's|GRADSPREFIX|%{_prefix}|g' > $RPM_BUILD_ROOT/etc/profile.d/grads.sh
%endif

%files
%doc COPYRIGHT __dist_docs/html
%{_bindir}/bufrscan
%{_bindir}/grads
%{_bindir}/gribmap
%{_bindir}/grib2scan
%{_bindir}/gribscan
%{_bindir}/stnmap
%{_bindir}/tif2ctl
%{_libdir}/libgradspy.so
%{_libdir}/libgradspy.so.2
%{_libdir}/libgradspy.so.2.0.0
%{_libdir}/libgxdCairo.so
%{_libdir}/libgxdCairo.so.2
%{_libdir}/libgxdCairo.so.2.0.0
%{_libdir}/libgxdummy.so
%{_libdir}/libgxdummy.so.0
%{_libdir}/libgxdummy.so.0.0.0
%{_libdir}/libgxdX11.so
%{_libdir}/libgxdX11.so.2
%{_libdir}/libgxdX11.so.2.0.0
%{_libdir}/libgxpCairo.so
%{_libdir}/libgxpCairo.so.2
%{_libdir}/libgxpCairo.so.2.0.0
%{_libdir}/libgxpGD.so
%{_libdir}/libgxpGD.so.2
%{_libdir}/libgxpGD.so.2.0.0
%{_includedir}/
%{_datadir}/grads/

# Da testare
%if "%{module_dir}" != ""
    %{module_dir}/%{name}/%{version}
%else
    /etc/profile.d/grads.sh
%endif

%changelog
* Wed Dec 23 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-34
- set wfont: optional size of the widget labels in pixels at the end
  (default: chosen from the window size, as before); new optional display
  plug-in entry gxdwfsz
* Fri Dec 11 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-33
- shfilt extension: restored the original spherepak sphere.F (the Fedora 40
  rewrite of the DO loops gave wrong sh_filt, sh_psi, sh_chi results)
- removed the gxyat and shape extensions (not built; use gxprint, draw shp);
  scripts/gxyat.gs detects Cairo from q gxconfig
- LATS extension no longer built by default (license not GPL compatible):
  rpmbuild --with lats to include it
- extension unit tests: gsf, re, shfilt (and lats) tested again
* Thu Dec 03 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-32
- Cairo display: after a window resize the TrueType text (set font 10-99)
  below or right of the old size was cut on redraw (the clipping rectangle
  of the characters kept the old size)
* Thu Dec 03 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-31
- set wfont family [bold|normal [normal|italic|oblique]]: font of buttons,
  drop menus and dialog boxes (Cairo display; message and no error with X11
  and in batch mode); new optional display plug-in entry gxdwfont
- arpal/shape/terraferma: land polygons (shapefiles/terraferma/*_world)
  made from the coasts and lakes of lres/mres/hres_world, the same vertices
  as draw map, lakes and closed seas left out (arpal/tools/mpd2shp.py)
- tif2ctl -h: examples, with the names of the variables (-n)
* Tue Dec 01 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-30
- command line history kept by default in interactive sessions
  ($HOME/.grads.log, before only with -H) and written after each command
- set grads off permanent: no logo and time label also after clear and
  display (Daniele Carnevale)
- map cache up to 20 MB, so hres_world stays in memory (Daniele Carnevale);
  fixed: a cached map whose name was the start of another one was used for
  it (mres_world after mres), cache read one byte at a time
- gxprint -crop x1 x2 y1 y2: image cut to a page rectangle (syntax of
  Daniele Carnevale); -crop alone cuts to the plot area as before
- gagmap.c: gbit() declared only with GRIB2 (Daniele Carnevale)
* Tue Dec 01 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-29
- tif2ctl: -n gives the names of the variables (e.g. r,g,b,a or
  name:description); the .aux.xml written by GDAL is removed after reading
- screen: error with rc 1 in batch mode (rc was 0)
- q udx/udxt/udc/udf without an extension table: message and rc 0 (since
  2.2.5-28 rc 1, which made the extension tests fail in rpmbuild)
- doc: how many colors can be defined and used (set rgb, ccols, clevs)
* Tue Dec 01 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-28
- command errors: the syntax of the command (Usage:) after a syntax error,
  for all commands; "Did you mean" for unknown commands, set and q options
  and draw objects
- errors that returned 0 now return 1 (draw, redraw, clear, disable, q,
  several set options); set timelab/warn/stnprint named another option
- set xlab/ylab/clab: label format checked (a %s could crash GrADS)
- fixes: define restores E on error, pdefwrite without file name, exec and
  draw title buffer overruns, gxprint -e below 1 inch, set mpvals, mpdset
  and imprun file names in mixed case, history options
- doc: command pages checked against the code and corrected
* Tue Dec 01 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-27
- set gxout rgb: d r;g;b[;alpha] (values 0-255) draws an image with true
  colors, without the color table, on screen and with gxprint (Cairo)
- q rgb: the colors 0-15 and those defined with set rgb, one per line as
  the arguments of set rgb; gxqrgb (declared since 2.2.1) implemented
- set rgb: color 2048 refused (it was accepted and ignored), also for tiles
* Mon Nov 30 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-26
- grfill: cells of color -1 (set ccols -1, set black, outside cmin/cmax)
  are not filled, as in shaded; level of each cell found by bisection,
  much faster with many levels
- user defined extensions: a command of 1024 characters or more no longer
  corrupts the extension table (crash of a later command)
- libdvd.gex: new function floor(expr[,div])
- tif2ctl: TDEF time from the file name (or the TIFF DateTime tag),
  variables r g b a for RGB(A) images, reduced grid with -z
* Mon Nov 30 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-25
- gxprint -crop: only what is inside the frame (no frame line, no
  background); xNN/yNN give the size of the cut image, proportions kept
* Mon Nov 30 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-24
- gxprint -crop: image cut to the plot area of the last plot
- gxprint in WebP format (lossless, or lossy with -q); BuildRequires
  libwebp-devel
- shaded plots: no read of uninitialized side flags (valgrind)
* Fri Nov 27 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-23
- reads of uninitialized memory found by valgrind: attributes read
  from netCDF/HDF files ('q attr'), UNDEF attribute name in descriptor
  files, script parsing (cmpch)
* Fri Nov 27 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-22
- HDF5: built with the default API of the installed library (1.12+),
  no longer forced to the 1.10 API (H5_USE_110_API)
* Fri Nov 27 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-21
- ams extension (match, sed): PCRE2 instead of the end-of-life PCRE1;
  BuildRequires pcre2-devel; sed no longer leaks its result
* Wed Nov 25 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-20
- crosshair cursor of the theme while 'q pos' waits for the mouse
- 'set dbuff hold|release': redraw off screen and show it at once,
  without clearing the window or the widgets (no flicker)
* Tue Nov 24 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-19
- percentile: faster (selection), undefined members skipped, no crash
- tshift no longer changes the time axis of the source variable;
  shift, raigrid, bterp: undefined mask, memory leaks, checks
* Tue Nov 24 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-18
- X11 display: 'screen show' scales the saved screen to a resized window
  (XRender) and 'screen save' after a resize saves the whole window
* Tue Nov 24 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-17
- window title: grads -T title and 'set wtitle title' (Cairo and X11)
* Tue Nov 24 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-16
- coll2gr: linear X axis, the result can be combined with file grids
- set rband line (X11): line from the click point to the pointer
- q xy2gr, q w2gr: no crash on plots with a time axis
* Mon Nov 23 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-15
- reset/reinit no longer clear the display plug-in name and the window
  geometry given on the command line ('q gxconfig' showed an empty name)
* Mon Nov 23 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-14
- 'q gxconfig': the lines are also returned in 'result', so a script can
  find out the display plug-in (Cairo or X11)
* Thu Nov 19 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-13
- tif2ctl: GrADS descriptor files for GeoTIFF rasters (read directly when
  uncompressed and geographic, otherwise converted with GDAL)
- Documentation of the ARPAL additions (arpal.html, bilin/bicub, tif2ctl,
  collect/coll2gr, q config, swap/dbuff, widgets on Cairo)
- Cairo display: saved screens are pixmaps on the X server, 'screen show'
  no longer sends the whole image through the network (ssh -X)
* Wed Nov 18 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-12
- 'q pos keys' (also with nowait/pointer): key presses in the graphics
  window are returned as class 4 with the X keysym and the modifiers
  (Cairo and X11 displays); without 'keys' they are discarded as before
* Wed Nov 18 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-11
- Cairo display, double buffering: window resize recreates the background
  pixmap and redraws the displayed image scaled (enlarged part was black)
* Wed Nov 18 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-10
- Cairo display: 'swap' no longer leaks two cairo contexts per call; the
  background buffer is copied to the window in one operation
* Wed Nov 18 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-9
- 'q config' shows the full release (configure --with-release, set by the
  spec to %%{version}-%%{release})
* Wed Nov 18 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-8
- 'screen dump N file.png' and 'screen load N file.png': saved screens to
  and from PNG files (Cairo display); after a 'screen show' the window is
  redrawn with the screen scaled when it is resized
- 'set gxout grfill' much faster on large grids (cells of the same color
  filled as one polygon per row run)
* Tue Nov 17 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-7
- ARPAL extensions (libdvd.gex): bilin(expr,lon,lat) and bicub(expr,lon,lat),
  bilinear and bicubic interpolation of expr at a lon,lat point; the result
  varies like the other dimensions (e.g. a vertical profile)
* Thu Nov 12 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-6
- 'q pos pointer' ('q bpos pointer'): current position of the mouse pointer
  in page units with no click required (Cairo and X11 displays); outside
  the graphics window the result is -999.9 -999.9 -1 -1 (also under
  XWayland, where the server keeps reporting the last position seen inside)
- The -d option (graphics display back end) works again with the Athena
  GUI: the X toolkit took it as -display ("Can't open display")
- Source0 is the tip of the branch named after the version in
  davidesacchetti/GrADS (the v2.2.5 tag of paolo-oliveri/GrADS lacks the
  later fixes); new release.sh to make a release
* Wed Nov 11 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-5
- gradspy 'result' with regridding functions (re, re2): no more crash
  (result grid not bound to a file in re.c, libmf.c, libipc.c) and the
  coordinates returned are those of the result grid (gadoexpr)
* Wed Nov 11 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-4
- Cairo display: no read past the end of the selection table for a
  cascade item in a fourth level drop menu
- User defined extensions (gaudx.c): messages limited to the buffer size,
  fixed trimming of the table file name and of the table lines, resources
  released on errors
- autom4te.cache no longer under version control
* Thu Nov 05 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-3
- Cairo display: a widget drawn again reuses its slot in the list of
  displayed objects (drop menus no longer stop working after many redraws)
* Thu Nov 05 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-2
- Cairo display: stable drop menus; cascade menus open/close only when
  the pointer rests on an item, no switch to other drop menus on hover
- Added hres_world, lres_world, mres_world map files (arpal/data)
* Thu Nov 05 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-1
- Cairo display: long drop menus fit below the header; the release of
  the click opening a menu no longer selects an item
- collect accepts all dimensions fixed; coll2gr with only X varying
  returns a 1-D section (oblique sections of 2-D variables, define)
* Thu Nov 05 2026 ARPAL Sistemi CMI <sistemi.cmi@arpal.liguria.it> - 2.2.5-0
- Cairo display: restored widgets (buttons, rubber bands, drop menus),
  dialog boxes and screen save/show/free
* Wed Nov 19 2025 Paolo Oliveri <paul@oliveri.info> - 2.2.4-0
- Updated codebase
* Wed Jun 4  2025 Paolo Oliveri <paul@oliveri.info> 2.2.3-4
- Rebuilt for RHEL 9
* Fri May 30 2025 Paolo Oliveri <paul@oliveri.info> 2.2.3-4
- Rebuilt for RHEL 10
* Thu May 29 2025 Paolo Oliveri <paul@oliveri.info> - 2.2.3-4
- Bugfix on grads.c for multiple window handling on GrADSPy, Rebuilt for Fedora 42
* Thu Oct 17 2024 Paolo Oliveri <paul@oliveri.info> - 2.2.3-3
- Added font4.dat, stddev.gsf, reset message now can be silenced, bugfix in prevdir.gsf
* Tue May 7  2024 Paolo Oliveri <paul@oliveri.info> - 2.2.3-2
- Rebuilt for Fedora 40 and RHEL 9
* Tue Apr 23 2024 Paolo Oliveri <paul@oliveri.info> - 2.2.3-2
- Rebuilt for RHEL 8
* Mon Apr 22 2024 Paolo Oliveri <paul@oliveri.info> - 2.2.3-2
- Rebuilt for usage of newer G2CLIB package with jasper compression and changed GASCRP environment
* Wed Nov 29 2023 Paolo Oliveri <paul@oliveri.info> - 2.2.3-1
- Patched gex.mk for overriding compiler flags and set optimization flag O1 (with O2 global variable loading in grads scripts or function resulted in a segmentation fault)
* Mon Nov 20 2023 Paolo Oliveri <paul@oliveri.info> - 2.2.3-0
- Rebuilt for Fedora 39
* Fri Nov 17 2023 Paolo Oliveri <paul@oliveri.info> - 2.2.3-0
- Rebuilt for Fedora 38
* Fri Nov 17 2023 Paolo Oliveri <paul@oliveri.info> - 2.2.3-0
- Rebuilt for RHEL 7
* Thu Nov 16 2023 Paolo Oliveri <paul@oliveri.info> - 2.2.3-0
- Rebuilt for RHEL 8
* Tue Oct 24 2023 Paolo Oliveri <paul@oliveri.info> - 2.2.3-0
- Build for RHEL 9
