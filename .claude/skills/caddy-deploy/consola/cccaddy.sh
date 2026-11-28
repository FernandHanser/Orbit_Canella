# cccaddy — consola del servidor de pruebas (Caddy + proyectos + runners), estilo cc / eDEX-UI.
# Se carga desde ~/.bashrc:  [ -f <ruta>/cccaddy.sh ] && . <ruta>/cccaddy.sh
#
#   cccaddy        abre la consola (pide usuario y clave la primera vez en esta terminal)
#   cccaddy -n     olvida usuario y clave y los vuelve a pedir
#
# Las acciones corren en el servidor con PowerShell Remoting (cccaddy_remoto.ps1), solo sobre
# Caddy, los servicios de C:\Caddy\sitios y sus runners. La clave vive en memoria de esta
# terminal; a PowerShell se le pasa por el entorno de ese proceso, nunca en la línea de comandos.
# CCSRV_SIMULADO=1 cccaddy  -> datos de prueba, sin conectarse.

CCC_SERVIDOR=${CCC_SERVIDOR:-srv-desait5}
CCC_IP=${CCC_IP:-128.1.200.70}
CCC_USUARIO_DEFECTO=${CCC_USUARIO_DEFECTO:-itcanella@consultoria.local}
CCC_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# ---------------------------------------------------------------- utilidades de dibujo
# Las mismas de cc (si .bashrc ya las definió, se usan esas).
declare -F _cc_fit >/dev/null || _cc_fit() {
  local __s=$2 __w=$3
  (( ${#__s} > __w )) && __s="${__s:0:$((__w-1))}…"
  printf -v "$1" "%s%*s" "$__s" $(( __w - ${#__s} )) ""
}
declare -F _cc_rule >/dev/null || _cc_rule() {
  local k=$(( $3 - ${#1} - ${#2} - 2 )) s
  (( k < 3 )) && k=3
  printf -v s '%*s' "$k" ''
  printf '%s%s %s%s %s%s%s\n' "$T" "$1" "$L" "${s// /─}" "$T" "$2" "$R"
}

# Llama a la parte remota. Salida: líneas sin \r. Código 1 si devolvió ERROR.
_ccc_ps() {
  local accion=$1 servicio=$2 etiqueta=${3:-consultando $CCC_SERVIDOR} tmp pid f=0 ini salida
  tmp=$(mktemp)
  CCSRV_USUARIO="$_CCC_U" CCSRV_CLAVE="$_CCC_P" powershell.exe -NoProfile -NonInteractive \
    -ExecutionPolicy Bypass -File "$(cygpath -w "$CCC_DIR/cccaddy_remoto.ps1")" \
    -Accion "$accion" -Servicio "$servicio" -Servidor "$CCC_SERVIDOR" >"$tmp" 2>&1 &
  pid=$!
  ini=${EPOCHREALTIME/[.,]/}
  while kill -0 "$pid" 2>/dev/null; do
    _ccc_spin "$etiqueta" $(( f++ )) "$ini"
    sleep 0.1
  done
  wait "$pid"
  salida=$(tr -d '\r' <"$tmp"); rm -f "$tmp"
  printf '%s\n' "$salida"
  [[ $salida != ERROR\|* ]]
}

# Un cuadro de la animación de carga. En la tabla va en la línea de mensajes; en el acceso, en su línea.
_ccc_spin() {
  local cuadros=(⠋ ⠙ ⠹ ⠸ ⠼ ⠴ ⠦ ⠧ ⠇ ⠏) ms
  ms=$(( ( ${EPOCHREALTIME/[.,]/} - $3 ) / 100000 ))
  local texto="${B}${cuadros[$2 % 10]}$R $C$1$T · $(( ms / 10 )).$(( ms % 10 ))s$R"
  if [ "$_ccc_modo" = tabla ]; then
    msg=$texto; _ccc_draw >&2
  else
    printf '\r\e[K  %s' "$texto" >&2
  fi
}

# Edad legible de un epoch, como en cc. Deja texto en _ccc_age y color en _ccc_agec.
_ccc_edad() {
  local s=$(( _ccc_now - $1 ))
  if (( $1 == 0 )); then _ccc_age="-"; _ccc_agec=$T
  elif (( s < 3600 )); then _ccc_age="$(( s / 60 ))m"; _ccc_agec=$B
  elif (( s < 86400 )); then _ccc_age="$(( s / 3600 ))h"; _ccc_agec=$B
  elif (( s < 2592000 )); then _ccc_age="$(( s / 86400 ))d"; _ccc_agec=$C
  else _ccc_age="$(( s / 2592000 ))mes"; _ccc_agec=$L; fi
}

# ---------------------------------------------------------------- estado del servidor
# Llena los arreglos de la tabla a partir de "estado".
_ccc_cargar() {
  local salida linea tipo a b c d e f g h i
  nom=() dis=() tip=() est=() pue=() sal=() com=() epo=() url=() gh=() rut=() rep=() int=()
  local publicos=""
  salida=$(_ccc_ps estado "" "consultando $CCC_SERVIDOR") || { _ccc_err=$salida; return 1; }
  _ccc_err=""
  while IFS='|' read -r tipo a b c d e f g h i; do
    case $tipo in
      CADDY)  nom+=("$a"); dis+=("caddy.service"); tip+=(proxy); est+=("$b"); pue+=("-"); sal+=("-")
              com+=("$d"); epo+=(0); url+=(""); gh+=(""); rut+=('C:\Caddy'); rep+=("-"); int+=("") ;;
      SITIO)  nom+=("$a"); dis+=("${a,,}.service"); tip+=(app); est+=("$b"); pue+=(":$c → :$d"); sal+=("$e")
              com+=("$f"); epo+=("${g:-0}"); url+=("https://$CCC_IP:$c"); rut+=("${h:--}"); int+=("$d")
              publicos+="${publicos:+ }:$c"
              i=${i#git@github.com:}; i=${i#https://github.com/}; i=${i%.git}
              gh+=("${i:+https://github.com/$i/actions}"); rep+=("${i:--}") ;;
      RUNNER) nom+=("$a"); dis+=("$c-runner.service"); tip+=(runner); est+=("$b"); pue+=("-"); sal+=("-")
              com+=("-"); epo+=(0); url+=(""); gh+=(""); rut+=("C:\\actions-runner\\$c"); rep+=("-"); int+=("") ;;
    esac
  done <<<"$salida"
  # Caddy escucha en los puertos públicos de todos los sitios
  for (( a = 0; a < ${#tip[@]}; a++ )); do [ "${tip[a]}" = proxy ] && pue[a]=${publicos:--}; done
  printf -v _ccc_hora '%(%H:%M:%S)T' -1
}

# ---------------------------------------------------------------- pantalla
_ccc_draw() {
  local E=$'\e[K\n' out=$'\e[H' hora ch x i k k1="" k2="" k3="" fecha dsem mes P n=${#nom[@]}
  local caidos=0 fn ft fe fp fs fc fa num etxt ecol stxt scol linea
  printf -v _ccc_now '%(%s)T' -1
  printf -v hora '%(%H:%M:%S)T' -1
  for (( i = 0; i < ${#hora}; i++ )); do
    ch=${hora:i:1}; [ "$ch" = ":" ] && x=10 || x=$ch
    k1+="${F1[x]} "; k2+="${F2[x]} "; k3+="${F3[x]} "
  done
  printf -v dsem '%(%w)T' -1; printf -v mes '%(%m)T' -1
  printf -v fecha '%s %(%d)T %s %(%Y)T' "${dias[dsem]}" -1 "${meses[10#$mes-1]}" -1
  for (( i = 0; i < n; i++ )); do [ "${est[i]}" != Running ] && (( caidos++ )); done
  P=(
    "$B$k1$R" "$B$k2$R" "$B$k3$R"
    "${T}FECHA ${C}$fecha$R"
    "${T}USER  ${C}${_CCC_U%%@*}${T}  HOST ${C}$CCC_SERVIDOR$R"
    "${T}SERVICIOS ${C}$n${T}  CAÍDOS $( (( caidos )) && printf '%s' "$W" || printf '%s' "$M")$caidos$R"
  )
  out+="$E$rule1$E"
  for i in "${!banner[@]}"; do
    out+=$'\e[1;38;5;'"${grad[$i]}m${banner[$i]}$R"
    (( side )) && out+="     ${P[$i]}"
    out+="$E"
  done
  out+="$C  ░▒▓ Fernand J. Hanser ▓▒░  $M// Servidor de pruebas $CCC_IP //$R$E$E"
  # Tabla de servicios: marco fino gris, estado con punto de color, fila elegida en gris oscuro.
  local GB=$'\e[0;38;5;240m' GH=$'\e[1;38;5;250m' GT=$'\e[22;38;5;252m' GD=$'\e[22;38;5;244m' \
        GOK=$'\e[22;38;5;114m' GER=$'\e[22;38;5;203m' GAM=$'\e[22;38;5;179m' SEL=$'\e[48;5;237m' \
        GN=$'\e[1;38;5;255m' fila bg punto etxt
  local izq="─ servicios " der=" $CCC_SERVIDOR · $_ccc_hora ─" lin
  printf -v lin '%*s' $(( tw - 2 - ${#izq} - ${#der} )) ''
  out+="$GB┌$izq${lin// /─}$der┐$R$E"
  out+="$GB│$GH$hdrow$GB│$R$E"
  printf -v lin '%*s' $(( tw - 2 )) ''
  out+="$GB├${lin// /─}┤$R$E"
  (( n == 0 )) && { _cc_fit fila "  (sin datos)" $(( tw - 2 )); out+="$GB│$GD$fila$GB│$R$E"; }
  for (( k = 0; k < n; k++ )); do
    printf -v num '%02d' $(( k + 1 ))
    case ${est[k]} in
      Running)  punto=$GOK; etxt="activo" ;;
      Stopped)  punto=$GER; etxt="detenido" ;;
      NoExiste) punto=$GD;  etxt="no existe" ;;
      *)        punto=$GAM; etxt="${est[k],,}" ;;
    esac
    _cc_fit fn "${dis[k]}" "$maxn"; _cc_fit ft "${tip[k]}" 7; _cc_fit fe "$etxt" 10
    _cc_fit fp "${pue[k]}" 15
    case ${sal[k]} in
      200) stxt="200 OK"; scol=$GOK ;;
      -)   stxt="—";      scol=$GD ;;
      *)   stxt="${sal[k]}"; scol=$GER ;;
    esac
    _cc_fit fs "$stxt" 9; _cc_fit fc "${com[k]}" 9
    _ccc_edad "${epo[k]}"; [ "$_ccc_age" = "-" ] && _ccc_age="—"; _cc_fit fa "$_ccc_age" 5
    bg=""; (( k == cur )) && bg=$SEL
    if (( k == cur )); then fila="$bg$GN ▸$num  $fn" ; else fila="$bg$GD  $num  $GT$fn"; fi
    fila+=" $GD$ft $punto●$GT $fe $GT$fp $scol$fs $GD$fc $GD$fa "
    out+="$GB│$R$fila$R$GB│$R$E"
  done
  out+="$GB└${lin// /─}┘$R$E"

  out+="$E"
  out+="$keys$E$E"
  out+="  $msg$E"
  out+="$L└──╼ ${B}root@cccaddy$T:$C~$T# $R"$'\e[J'
  printf '%s' "$out"
}

# Pide usuario y clave dentro de la pantalla (sin la ventana de Windows).
_ccc_login() {
  local u
  printf '\e[2J\e[H\e[?25h' >&2
  printf '\n%s' "$(_cc_rule "ACCESO" "$CCC_SERVIDOR" 76)" >&2
  for i in "${!banner[@]}"; do printf '\e[1;38;5;%sm%s%s\n' "${grad[$i]}" "${banner[$i]}" "$R" >&2; done
  printf '\n%s  %s%s\n\n' "$T" "${1:-Cuenta de administrador del servidor}" "$R" >&2
  printf '  %sUSUARIO%s [%s%s%s]: ' "$T" "$R" "$C" "$CCC_USUARIO_DEFECTO" "$R" >&2
  IFS= read -r u </dev/tty || return 1
  _CCC_U=${u:-$CCC_USUARIO_DEFECTO}
  printf '  %sCLAVE%s: ' "$T" "$R" >&2
  IFS= read -rs _CCC_P </dev/tty || return 1
  printf '\n\n' >&2
  printf '\e[?25l' >&2
}

# Muestra un log en less (al final del archivo). q vuelve a la consola.
_ccc_log() {
  local salida
  salida=$(_ccc_ps log "$1" "leyendo log de ${dis[cur]}") || { msg="$W✚ ${salida#ERROR|*|}$R"; return; }
  printf '\e[?25h\e[?1049l' >&2
  printf '%s\n' "$salida" | sed -e 's/^ARCHIVO|/== /' -e 's/^LOG|//' | less -R +G
  printf '\e[?1049h\e[?25l\e[2J' >&2
}

cccaddy() {
  [ "$1" = "-n" ] && unset _CCC_U _CCC_P
  local B=$'\e[1;38;5;87m' C=$'\e[0;38;5;80m' M=$'\e[0;38;5;37m' L=$'\e[0;38;5;30m' \
        T=$'\e[0;38;5;245m' W=$'\e[1;38;5;204m' H=$'\e[1;38;5;16;48;5;80m' S=$'\e[1;38;5;16;48;5;195m' X=$'\e[1;38;5;196m' R=$'\e[0m'
  local grad=(87 87 80 44 37 30)
  local banner=(
'   ██████╗ █████╗ ██████╗ ██████╗ ██╗   ██╗'
'  ██╔════╝██╔══██╗██╔══██╗██╔══██╗╚██╗ ██╔╝'
'  ██║     ███████║██║  ██║██║  ██║ ╚████╔╝ '
'  ██║     ██╔══██║██║  ██║██║  ██║  ╚██╔╝  '
'  ╚██████╗██║  ██║██████╔╝██████╔╝   ██║   '
'   ╚═════╝╚═╝  ╚═╝╚═════╝ ╚═════╝    ╚═╝   '
  )
  local F1=("█▀█" " ▀█" "▀▀█" "▀▀█" "█ █" "█▀▀" "█▀▀" "▀▀█" "█▀█" "█▀█" " ")
  local F2=("█ █" "  █" "█▀▀" " ▀█" "▀▀█" "▀▀█" "█▀█" "  █" "█▀█" "▀▀█" "▪")
  local F3=("▀▀▀" "  ▀" "▀▀▀" "▀▀▀" "  ▀" "▀▀▀" "▀▀▀" "  ▀" "▀▀▀" "▀▀▀" "▪")
  local dias=(DOM LUN MAR MIÉ JUE VIE SÁB) meses=(ENE FEB MAR ABR MAY JUN JUL AGO SEP OCT NOV DIC)
  local nom=() dis=() tip=() est=() pue=() sal=() com=() epo=() url=() gh=() rut=() rep=() int=()
  local _ccc_modo=acceso _ccc_err="" _ccc_hora="" _ccc_now _ccc_age _ccc_agec msg="" cur=0 key rest rc intentos=0 salida
  local width height side maxn=22 tw rule1 rule3 hdrow keys hd s

  width=$( { stty size </dev/tty; } 2>/dev/null | cut -d' ' -f2); [ "${width:-0}" -gt 0 ] 2>/dev/null || width=100
  side=0; (( width >= 80 )) && side=1
  # Ancho: borde + "  NN  " + unidad + tipo + punto/estado + puertos + salud + rev + edad + borde
  tw=$(( 2 + 6 + maxn + 1 + 7 + 1 + 2 + 10 + 1 + 15 + 1 + 9 + 1 + 9 + 1 + 5 + 1 ))
  (( tw > width - 1 )) && tw=$(( width - 1 ))
  rule1=$(_cc_rule "PANEL" "SYSTEM" "$tw"); rule3=$(_cc_rule "" "" "$tw")
  # Encabezado con los mismos anchos que las filas
  local h1 h2 h3 h4 h5 h6 h7
  _cc_fit h1 "UNIDAD" "$maxn"; _cc_fit h2 "TIPO" 7; _cc_fit h3 "ESTADO" 12; _cc_fit h4 "PUERTOS" 15
  _cc_fit h5 "SALUD" 9; _cc_fit h6 "REV" 9; _cc_fit h7 "EDAD" 5
  hdrow="  ID  $h1 $h2 $h3 $h4 $h5 $h6 $h7 "
  # Teclas: cuadrícula de 2 filas x 5 columnas, alineadas
  local tk=("↑↓" "Enter" "i" "d" "r" "c" "u" "g" "F5" "Esc") \
        te=("mover" "ver log" "iniciar" "detener" "reiniciar" "recargar" "abrir sitio" "actions" "refrescar" "salir") \
        fila1="" fila2="" celda tecla izq
  for k in "${!tk[@]}"; do
    izq=$(( (5 - ${#tk[k]}) / 2 )); printf -v tecla '%*s%s%*s' "$izq" "" "${tk[k]}" $(( 5 - ${#tk[k]} - izq )) ""
    _cc_fit celda "${te[k]}" 11
    celda=" $H$tecla$R $T$celda$R"
    (( k < 5 )) && fila1+=$celda || fila2+=$celda
  done
  # Línea en blanco entre filas: si no, los recuadros de color se ven como un solo botón
  keys="$fila1"$'\e[K\n\e[K\n'"$fila2"

  printf '\e[?1049h\e[?25l\e[2J' >&2
  trap 'printf "\e[?25h\e[?1049l" >&2; trap - INT; return 130' INT

  # --- acceso: se pide hasta 3 veces si el usuario o la clave no sirven
  while :; do
    if [ -z "$_CCC_U" ] || [ -z "$_CCC_P" ]; then
      [ -n "$CCSRV_SIMULADO" ] && { _CCC_U=simulado; _CCC_P=x; } || \
        _ccc_login "${_ccc_err:+${_ccc_err##*|}}" || { printf '\e[?25h\e[?1049l' >&2; return 1; }
    fi
    _ccc_cargar && { _ccc_modo=tabla; break; }
    if [[ $_ccc_err == ERROR\|acceso\|* ]] && (( ++intentos < 3 )); then unset _CCC_P; continue; fi
    msg="$W✚ ${_ccc_err#ERROR|*|}$R"; _ccc_modo=tabla; break
  done

  # Para pruebas: dibuja una vez y sale
  if [ -n "$CCC_UNA_VEZ" ]; then _ccc_draw >&2; printf "\e[?25h\e[?1049l
" >&2; trap - INT; return 0; fi

  while :; do
    _ccc_draw >&2
    IFS= read -rsn1 -t 1 key </dev/tty; rc=$?
    (( rc > 128 )) && continue                        # sin tecla: solo el reloj
    (( rc != 0 )) && break
    case $key in
      $'\e')
        rest=""; IFS= read -rsn4 -t 0.05 rest </dev/tty
        case $rest in
          '[A'|'OA') (( cur > 0 )) && (( cur-- )) ;;
          '[B'|'OB') (( cur < ${#nom[@]} - 1 )) && (( cur++ )) ;;
          '[15~')    msg="$B… consultando $CCC_SERVIDOR$R"; _ccc_draw >&2
                     _ccc_cargar && msg="$M✔ estado actualizado$R" || msg="$W✚ ${_ccc_err#ERROR|*|}$R" ;;
          '') break ;;
        esac ;;
      ' ') msg="$B… consultando $CCC_SERVIDOR$R"; _ccc_draw >&2
           _ccc_cargar && msg="$M✔ estado actualizado$R" || msg="$W✚ ${_ccc_err#ERROR|*|}$R" ;;
      i|I|d|D|r|R)
        local acc verbo
        case $key in i|I) acc=iniciar; verbo=Iniciar ;; d|D) acc=detener; verbo=Detener ;; *) acc=reiniciar; verbo=Reiniciar ;; esac
        if [ "$acc" != iniciar ]; then
          msg="$W¿$verbo ${dis[cur]}?$R ${T}s/n$R"; _ccc_draw >&2
          IFS= read -rsn1 key </dev/tty
          [[ $key == [sS] ]] || { msg="${T}cancelado$R"; continue; }
        fi
        msg="$B… $acc ${dis[cur]}$R"; _ccc_draw >&2
        if salida=$(_ccc_ps "$acc" "${nom[cur]}" "$acc ${dis[cur]}"); then
          _ccc_cargar; msg="$M✔ ${dis[cur]}: ${salida##*|}$R"
        else msg="$W✚ ${salida#ERROR|*|}$R"; fi ;;
      l|L|'') _ccc_log "${nom[cur]}" ;;
      c|C)
        msg="$B… validando y recargando Caddy$R"; _ccc_draw >&2
        if salida=$(_ccc_ps recargar "" "validando y recargando Caddy"); then msg="$M✔ Caddy recargado$R"
        else msg="$W✚ ${salida#ERROR|*|}$R"; fi ;;
      u|U) if [ -n "${url[cur]}" ]; then cmd.exe //c start "" "${url[cur]}" >/dev/null 2>&1; msg="$M✔ abriendo ${url[cur]}$R"
           else msg="${T}solo los proyectos tienen URL$R"; fi ;;
      g|G) if [ -n "${gh[cur]}" ]; then cmd.exe //c start "" "${gh[cur]}" >/dev/null 2>&1; msg="$M✔ abriendo GitHub Actions$R"
           else msg="${T}sin repositorio de GitHub para ${dis[cur]}$R"; fi ;;
      q|Q) break ;;
    esac
  done
  trap - INT
  printf '\e[?25h\e[?1049l' >&2
  printf '%s  > cccaddy :: sesión cerrada%s\n\n' "$B" "$R" >&2
}
