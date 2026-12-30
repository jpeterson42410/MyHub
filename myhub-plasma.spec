%global upstream_name MyHub

Name:           myhub-plasma
Version:        1.2.2
Release:        1%{?dist}
Summary:        All-in-one dashboard widget and local backend for KDE Plasma 6
License:        MIT
URL:            https://github.com/jpeterson42410/%{upstream_name}
Source0:        %{url}/archive/v%{version}/%{upstream_name}-%{version}.tar.gz

Provides:       myhub = %{version}-%{release}
BuildArch:      noarch
BuildRequires:  desktop-file-utils
BuildRequires:  systemd-rpm-macros
Requires:       curl
Requires:       hicolor-icon-theme
Requires:       plasma-workspace
Requires:       python3

%description
MyHub is a dark-mode desktop dashboard for KDE Plasma 6 and universal Linux
desktops, backed by a lightweight zero-dependency Python 3 local service. It
includes weather, moon phase, daily fortune, shuffled multi-source RSS news,
and optional Google Calendar and Google Tasks integration.

%prep
%autosetup -n %{upstream_name}-%{version}

%build
# Pure QML/Python package; no compilation required.

%install
# KDE Plasma 6 widget
install -d %{buildroot}%{_datadir}/plasma/plasmoids/org.myhub.plasma
cp -a plasmoid/. %{buildroot}%{_datadir}/plasma/plasmoids/org.myhub.plasma/
find %{buildroot}%{_datadir}/plasma/plasmoids/org.myhub.plasma \
    \( -name '__pycache__' -o -name '*.pyc' \) -exec rm -rf {} +

# Shared zero-dependency Python 3 local backend + web UI
install -d %{buildroot}%{_datadir}/myhub/backend
install -Dm0755 backend/server.py %{buildroot}%{_datadir}/myhub/backend/server.py
sed -i '1s|^#!/usr/bin/env python3$|#!/usr/bin/python3|' %{buildroot}%{_datadir}/myhub/backend/server.py
install -Dm0644 backend/fortunes.py %{buildroot}%{_datadir}/myhub/backend/fortunes.py
install -Dm0644 backend/moon.py %{buildroot}%{_datadir}/myhub/backend/moon.py
cp -a backend/web %{buildroot}%{_datadir}/myhub/backend/

# Systemd user service for local backend
install -d %{buildroot}%{_userunitdir}
cat <<'EOF' > %{buildroot}%{_userunitdir}/myhub-plasma.service
[Unit]
Description=MyHub Plasma Local Backend (Weather, Moon, Fortune, News, Google Calendar & Tasks)
After=network-online.target graphical-session.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 %{_datadir}/myhub/backend/server.py
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
EOF

# Universal Linux desktop launcher & icon
install -Dm0755 linux/myhub-desktop.sh %{buildroot}%{_bindir}/myhub-desktop
sed -i '1s|^#!/usr/bin/env bash$|#!/usr/bin/bash|' %{buildroot}%{_bindir}/myhub-desktop

install -Dm0644 linux/myhub-icon.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/myhub.svg

install -d %{buildroot}%{_datadir}/applications
cat <<'EOF' > %{buildroot}%{_datadir}/applications/myhub.desktop
[Desktop Entry]
Type=Application
Name=MyHub
Comment=All-in-one Weather, Moon Phase, Daily Fortune, Google Calendar, Google Tasks, and Shuffled News
Exec=myhub-desktop
Icon=myhub
Terminal=false
Categories=Utility;Network;
StartupWMClass=127.0.0.1__18742
EOF

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/myhub.desktop

%post
%systemd_user_post myhub-plasma.service

%preun
%systemd_user_preun myhub-plasma.service

%files
%license LICENSE
%doc README.md
%{_bindir}/myhub-desktop
%{_userunitdir}/myhub-plasma.service
%{_datadir}/applications/myhub.desktop
%{_datadir}/icons/hicolor/scalable/apps/myhub.svg
%{_datadir}/myhub/
%{_datadir}/plasma/plasmoids/org.myhub.plasma/

%changelog
* Wed Dec 30 2026 Jpeterson42410 <Jpeterson42410@users.noreply.github.com> - 1.2.2-1
- Initial Fedora COPR RPM package for MyHub Plasma
