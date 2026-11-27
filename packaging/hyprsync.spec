Name:           hyprsync
Version:        0.1.0
Release:        1%{?dist}
Summary:        Win+P style display mode toggle for Hyprland
License:        MIT
URL:            https://github.com/Ricardo-Castro-Gastelum/Hyprsync
Source0:        https://github.com/Ricardo-Castro-Gastelum/Hyprsync/archive/refs/tags/v%{version}.tar.gz
BuildArch:      noarch

Requires:       python3
Requires:       python3-gobject
Requires:       gtk-layer-shell
Requires:       hyprland
Recommends:     libnotify

%description
Hyprsync toggles between the normal per-monitor workspace layout and a
duplicated (mirrored) screen on Hyprland, like Win+P on Windows. It records
the previous layout so every change can be undone exactly.

%prep
%autosetup -n Hyprsync-%{version}

%build

%install
install -Dm755 bin/hyprsync %{buildroot}%{_bindir}/hyprsync
rm -rf %{buildroot}%{_libdir}/hyprsync
cp -R hyprsync %{buildroot}%{_libdir}/hyprsync
find %{buildroot}%{_libdir}/hyprsync -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
install -Dm644 hyprsync.desktop %{buildroot}%{_datadir}/applications/hyprsync.desktop
install -Dm644 LICENSE %{buildroot}%{_datadir}/licenses/%{name}/LICENSE
install -Dm644 README.es.md %{buildroot}%{_datadir}/doc/%{name}/README.es.md
install -Dm644 assets/hyprsync.png %{buildroot}%{_datadir}/doc/%{name}/hyprsync.png

%files
%license LICENSE
%doc README.md
%{_datadir}/doc/%{name}/README.es.md
%{_datadir}/doc/%{name}/hyprsync.png
%{_bindir}/hyprsync
%{_libdir}/hyprsync
%{_datadir}/applications/hyprsync.desktop

%changelog
* Fri Nov 27 2026 Ricardo Castro <ricardo@users.noreply.github.com> - 0.1.0-1
- Primera versión: mirror/extend, popup layer-shell y undo exacto.
