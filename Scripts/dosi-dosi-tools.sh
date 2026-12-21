#!/bin/bash
# dosi-dosi tools for MiSTer. Usage: bash dosi-dosi-tools.sh --help
set -u
export LC_ALL=C

root=${MISTER_ROOT:-/media/fat}
command_pipe=${MISTER_COMMAND_PIPE:-/dev/MiSTer_cmd}
root=${root%/}
root=${root:-/}
state_dir=${MISTER_STATE:-$root/dosi-dosi}
known_list=$state_dir/known.lst
new_list=$state_dir/new.lst

# A MiSTer Linuxán a realpath egyszerűbb lehet (-e nélkül): akkor readlink -f.
if realpath -e -- / >/dev/null 2>&1; then
    resolve() { realpath -e -- "$1"; }
    resolve_many() { xargs -0 -r realpath -e -- 2>/dev/null; }
else
    resolve() { [[ -e $1 ]] && readlink -f -- "$1"; }
    resolve_many() {
        local p
        while IFS= read -r -d '' p; do readlink -f -- "$p"; done 2>/dev/null
    }
fi

fail() {
    printf '%s\n' "$*" >&2
    return 1
}

# Újdonságok: a magok (_Arcade, _Console …) és a games mappa fájljai.
# Az első futás a kiinduló állapotot rögzíti, utána a megjelenő fájlok újak.
# A listák teljes, feloldott útvonalakat tartalmaznak, így az USB-re vagy
# hálózatra mutató games mappa is működik.
current_files() {
    (
        cd -- "$root" || exit 1
        shopt -s nullglob
        local -a tops=(_*/ games/)
        (( ${#tops[@]} )) || exit 0
        find -H "${tops[@]%/}" -type f ! -path $'*\n*' ! -path $'*\r*' \
            ! -name '.*' -print0 2>/dev/null |
            resolve_many
    ) | sort -u
}

scan() {
    mkdir -p -- "$state_dir" || return 1
    local current added merged
    current=$(mktemp "$state_dir/.most.XXXXXX") || return 1
    if ! current_files > "$current"; then
        rm -f -- "$current"
        fail "Could not build the file list: $root"
        return 1
    fi
    if [[ ! -f $known_list ]]; then
        mv -- "$current" "$known_list" || return 1
        : > "$new_list"
        printf 'Starting list saved (%d files). Files added from now on count as new.\n' \
            "$(wc -l < "$known_list")"
        return 0
    fi
    added=$(mktemp "$state_dir/.uj.XXXXXX") || { rm -f -- "$current"; return 1; }
    merged=$(mktemp "$state_dir/.osszes.XXXXXX") || { rm -f -- "$current" "$added"; return 1; }
    touch -- "$new_list"
    comm -13 "$known_list" "$current" > "$added"
    # A korábbi, még nem látott újdonságok maradnak, a törölt fájlok kiesnek.
    sort -u -- "$new_list" "$added" | comm -12 - "$current" > "$merged"
    mv -- "$merged" "$new_list" && mv -- "$current" "$known_list"
    printf 'Just arrived: %d · All new: %d\n' \
        "$(wc -l < "$added")" "$(wc -l < "$new_list")"
    rm -f -- "$added"
}

# Update All és utána scan. Az előzetes scan miatt a „Most érkezett”
# szám csak a frissítés hozamát mutatja. Ha az Update All újraindítja
# a gépet, a záró scan elmarad: ezt a bekapcsoláskori scan pótolja.
update() {
    local updater=${MISTER_UPDATER:-$root/Scripts/update_all.sh} status
    [[ -f $updater ]] || { fail "Update All not found: $updater"; return 1; }
    printf 'Saving state before the update…\n'
    scan || return 1
    bash "$updater"
    status=$?
    printf '\nLooking for new files…\n'
    scan || return 1
    news
    return "$status"
}

display_path() {
    local base
    base=$(resolve "$root" 2>/dev/null) || base=$root
    if [[ $base != / && $1 == "$base"/* ]]; then printf '%s\n' "${1#"$base"/}"
    else printf '%s\n' "$1"
    fi
}

news() {
    [[ -s $new_list ]] || { printf 'No new files.\n'; return 0; }
    local line count=0
    while IFS= read -r line; do
        count=$((count + 1))
        printf '%4d  %s\n' "$count" "$(display_path "$line")"
    done < "$new_list"
}

mark_seen() {
    [[ -s $new_list ]] || return 0
    local tmp
    tmp=$(mktemp "$state_dir/.uj.XXXXXX") || return 1
    if [[ $1 == --all ]]; then
        : > "$tmp"
    else
        grep -vxF -- "$1" "$new_list" > "$tmp"
    fi
    mv -- "$tmp" "$new_list"
}

entry_type() {
    local suffix=${1##*.}
    case "${suffix,,}" in
        rbf|mra|mgl) type=${suffix,,} ;;
        sh) type=script ;;
        *) type=file ;;
    esac
}

launch() {
    local path=$1 type
    entry_type "$path"
    case "$type" in
        rbf|mra|mgl) ;;
        *) fail 'Launchable formats: RBF, MRA or MGL.'; return 1 ;;
    esac
    local resolved
    resolved=$(resolve "$path" && printf '.') || return 1
    path=${resolved%$'\n.'}
    [[ -f $path ]] || { fail "Missing file: $path"; return 1; }
    [[ $path != *$'\n'* && $path != *$'\r'* ]] ||
        { fail 'Path contains a line break.'; return 1; }
    [[ -p $command_pipe ]] || { fail "MiSTer command pipe missing: $command_pipe"; return 1; }
    timeout 3 bash -c 'printf "load_core %s\n" "$1" > "$2"' _ "$path" "$command_pipe" ||
        { fail "MiSTer did not accept the command: $path"; return 1; }
    mark_seen "$path" || true
}

settings() {
    local profile=$1
    case "$profile" in
        MiSTer.ini|mister_alt_1.ini|mister_alt_2.ini|mister_alt_3.ini) ;;
        *) fail "Unknown INI profile: $profile"; return 1 ;;
    esac
    local path="$root/$profile"
    if [[ -e $path ]]; then
        local backup
        backup=$(mktemp "$path.backup.XXXXXX") || return 1
        if ! cp -- "$path" "$backup"; then
            rm -f -- "$backup"
            return 1
        fi
        printf 'Backup: %s\n' "$backup"
    fi
    "${EDITOR:-vi}" "$path"
}

browse() {
    local directory path choice index type mark item real
    local -a entries fresh=()
    local -A fresh_set
    directory=$(resolve "$1") || return 1
    [[ -d $directory ]] || { fail "Missing folder: $directory"; return 1; }
    while :; do
        fresh=()
        fresh_set=()
        if [[ -s $new_list ]]; then
            mapfile -t fresh < "$new_list"
            for item in "${fresh[@]}"; do fresh_set[$item]=1; done
        fi
        printf '\n%s\n' "$directory"
        printf '0  Exit   ..  Parent folder   i  INI profiles   n  New items (%d)\n' "${#fresh[@]}"
        entries=()
        while IFS= read -r -d '' path; do
            entries+=("$path")
            mark=
            if [[ -d $path ]]; then
                type=folder
                if (( ${#fresh[@]} )); then
                    real=$(resolve "$path" 2>/dev/null) || real=$path
                    index=0
                    for item in "${fresh[@]}"; do
                        [[ $item == "$real"/* ]] && index=$((index + 1))
                    done
                    (( index )) && mark=" [$index new]"
                fi
            else
                entry_type "$path"
                real=$(resolve "$path" 2>/dev/null) || real=$path
                [[ -n ${fresh_set[$real]:-} ]] && mark=' [NEW]'
            fi
            printf '%4d  %-7s %q%s\n' "${#entries[@]}" "$type" "${path##*/}" "$mark"
        done < <(find "$directory" -mindepth 1 -maxdepth 1 ! -name '.*' -print0 | sort -z)

        printf '> '
        IFS= read -r choice || return 0
        case "$choice" in
            0) return 0 ;;
            ..)
                directory=${directory%/*}
                directory=${directory:-/}
                ;;
            i)
                printf 'INI profile [0-3, Enter: back]> '
                IFS= read -r choice || return 0
                case "$choice" in
                    0) settings MiSTer.ini ;;
                    [1-3]) settings "mister_alt_$choice.ini" ;;
                esac
                ;;
            n)
                news
                if [[ -s $new_list ]]; then
                    printf 'Mark all as seen [y/N]> '
                    IFS= read -r choice || return 0
                    [[ $choice != y ]] || mark_seen --all
                fi
                ;;
            *)
                [[ $choice =~ ^[1-9][0-9]{0,8}$ ]] || continue
                index=$((choice - 1))
                (( index < ${#entries[@]} )) || continue
                path=${entries[index]}
                if [[ -d $path ]]; then
                    directory=$(resolve "$path") || return 1
                else
                    entry_type "$path"
                    case "$type" in
                        rbf|mra|mgl)
                            launch "$path" && return 0
                            ;;
                        script)
                            printf 'Run this script? %q [y/N] ' "$path"
                            IFS= read -r choice || return 0
                            [[ $choice != y ]] || bash "$path"
                            ;;
                        *)
                            printf 'File: %q\n' "$path"
                            ;;
                    esac
                fi
                ;;
        esac
    done
}

case "${1:-browse}" in
    browse) browse "${2:-$root}" ;;
    launch) [[ $# == 2 ]] && launch "$2" ;;
    settings) settings "${2:-MiSTer.ini}" ;;
    scan) scan ;;
    update) update ;;
    news) news ;;
    seen)
        if [[ ${2:-} == --all ]]; then mark_seen --all
        elif [[ $# == 2 ]]; then
            path=$(resolve "$2") && mark_seen "$path"
        else fail 'Usage: seen /path/file or seen --all'
        fi
        ;;
    -h|--help)
        cat <<'HELP'
dosi-dosi tools (SSH or Linux terminal):
  bash dosi-dosi-tools.sh [browse [folder]]
  bash dosi-dosi-tools.sh launch /full/path/game.mgl
  bash dosi-dosi-tools.sh settings [MiSTer.ini]
  bash dosi-dosi-tools.sh update           Update All, then look for new files
  bash dosi-dosi-tools.sh scan             look for new files (after an update)
  bash dosi-dosi-tools.sh news             list new files
  bash dosi-dosi-tools.sh seen file|--all  clear the "new" mark

New items: watches the files of the _* core folders and the games folder.
The first scan saves the starting state; files that appear later are new.
Launching a file clears its mark. Data: /media/fat/dosi-dosi
(override with MISTER_STATE).

The browser starts in /media/fat. For another drive or a network
share, give its folder after browse.
RBF/MRA/MGL: handed to MiSTer. SH: run after confirmation.
ROM files are listed in the browser; launching them directly needs an MGL.
A backup is made before an existing INI profile is edited.
INI changes take effect the next time MiSTer loads.
HELP
        ;;
    *) fail 'Unknown command. Help: --help' ;;
esac
