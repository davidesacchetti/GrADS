% installare tutte le dipendenze presenti su ../GRADS-DEPENDENCIES (vedi i vari readme_dvd.txt)
% gadap-2.0.2  libsx-2.08  libXaw3dXft-1.6.4 are needed

% i sorgenti dell'RPM sono la punta del branch 2.2.5 del fork (Source0 degli spec): vanno riscaricati a ogni release,
% altrimenti l'RPM prende il numero nuovo ma contiene il codice vecchio
# cd ..
# rm /root/rpmbuild/SOURCES/*

# git pull
# spectool -g -f -R opengrads.spec
# rpmbuild -ba opengrads.spec --define "__install_path /opt/grads" --define "module_dir /usr/share/Modules/modulefiles"
% con l'estensione LATS (licenza non GPL, solo uso interno) aggiungere: --with lats
# sudo dnf install ~/rpmbuild/RPMS/x86_64/grads-2.2.5-33.*.x86_64.rpm

% per provare modifiche non ancora nel push, dalla directory del progetto:
% git archive --prefix=GrADS-2.2.5/ -o /root/rpmbuild/SOURCES/2.2.5.tar.gz HEAD
% una release si fa con ./release.sh <N> (vedi i commenti in testa allo script)

# dnf install Xaw3d-devel cairo-devel g2clib-devel hdf hdf-devel hdf5-devel jasper-devel libXaw-devel libgeotiff-devel ncurses-devel netcdf-devel readline-devel shapelib-devel udunits2-devel

# rpmbuild -ba GrADS-2.2.5/opengrads.spec --define "__install_path /opt/grads" --define "module_dir /usr/share/Modules/modulefiles"

% la release (qui 33) e' quella di "Release:" in opengrads.spec; il suffisso e' .el8 su Rocky 8, .fc44 su Fedora 44
# dnf install /root/rpmbuild/RPMS/x86_64/grads-2.2.5-33.*.x86_64.rpm

% gradspy sta in /opt/grads/lib/libgradspy.so (variabile GAGPY, impostata da "module load grads")
% per mettere gradspy nel venv (ATTENZIONE: bisogna prima attivare il venv, altrimenti finisce in ~/.local):
pip install numpy setuptools
# per usare gradspy originale della versione di grads
mkdir -p /tmp/gradspy-build
cp /opt/other/GrADS-2.2.5/src/{gradspy.c,gradspy.h,setup.py} /tmp/gradspy-build/
pip install --no-build-isolation /tmp/gradspy-build
# per usare gradspy con la versione di davide
pip install --no-build-isolation /opt/other/gradspy
% verifica: deve stampare un percorso dentro il venv
python -c "import gradspy; print(gradspy.__file__)"
