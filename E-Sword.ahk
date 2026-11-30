CoordMode "Mouse", "Screen"
global YaEjecutado := false
~LButton::
{
    ; Obtener posición del mouse
    MouseGetPos &xpos, &ypos

    global YaEjecutado
    if !WinActive("ahk_exe e-Sword.exe")
    {
        return
    }
    ; Mostrar coordenadas
    ;ToolTip "X: " xpos " | Y: " ypos
    ;SetTimer () => ToolTip(), -1000
    ;posicion de esquina superior izquierda de la biblia: x:884, y:284

if (xpos >= 883 && xpos <= 1913 && ypos >= 336 && ypos <= 428)
    {

; =========================
; CTRL + L //Para biblia
; =========================
if (xpos >= 887 && xpos <= 965 && ypos >= 342 && ypos <= 364)
{
    Sleep 50
    Send "{LControl down}"
    Send "{LShift down}"
    Sleep 50

    Send "{F11 down}"
    Sleep 50
    Send "{F11 up}"

    Send "{LShift up}"
    Send "{LControl up}"
    return
}
; =========================
; ALTGR + 1 //REINA VALERA //NORMAL
; =========================
if (xpos >= 1223 && xpos <= 1307 && ypos >= 377 && ypos <= 399)
{
    Sleep 50
    Send "{LControl down}"

    Sleep 50
    Send "{LAlt down}"

    Sleep 50
    Send "{Blind}{Numpad1 down}"
    Sleep 50
    Send "{Blind}{Numpad1 up}"

    Sleep 50
    Send "{LAlt up}"

    Sleep 50
    Send "{LControl up}"

    Sleep 50
    Send "{Blind}{NumpadSub down}"
    Sleep 50
    Send "{Blind}{NumpadSub up}"
    return
}

; =========================
; ALTGR + 1 //REINA VALERA STRONG
; =========================
else if (xpos >= 969 && xpos <= 1067 && ypos >= 403 && ypos <= 418)
{
    Sleep 50
    Send "{LControl down}"
    Sleep 50
    Send "{LAlt down}"

    Sleep 50
    Send "{Blind}{Numpad0 down}"
    Sleep 50
    Send "{Blind}{Numpad0 up}"
    Sleep 50
    Send "{LAlt up}"

    Sleep 50
    Send "{LControl up}"

    Sleep 50
    Send "{Blind}{NumpadSub down}"
    Sleep 50
    Send "{Blind}{NumpadSub up}"
    return
}

; =========================
; ALTGR + 2 //PDT
; =========================
else if (xpos >= 1663 && xpos <= 1717 && ypos >= 404 && ypos <= 418)
{
    Sleep 50
    Send "{LControl down}"

    Sleep 50
    Send "{LAlt down}"

    Sleep 50
    Send "{Blind}{Numpad2 down}"
    Sleep 50
    Send "{Blind}{Numpad2 up}"

    Sleep 50
    Send "{LAlt up}"

    Sleep 50
    Send "{LControl up}"
    return
}

; =========================
; ALTGR + 3 //DHH
; =========================
else if (xpos >= 1451 && xpos <= 1500 && ypos >= 381 && ypos <= 397)
{
    Sleep 50
    Send "{LControl down}"

    Sleep 50
    Send "{LAlt down}"

    Sleep 50
    Send "{Blind}{Numpad3 down}"
    Sleep 50
    Send "{Blind}{Numpad3 up}"

    Sleep 50
    Send "{LAlt up}"

    Sleep 50
    Send "{LControl up}"
    return
}

; =========================
; ALTGR + 4 //LBLA
; =========================
else if (xpos >= 1368 && xpos <= 1426 && ypos >= 403 && ypos <= 425)
{
    Sleep 50
    Send "{LControl down}"

    Sleep 50
    Send "{LAlt down}"

    Sleep 50
    Send "{Blind}{Numpad4 down}"
    Sleep 50
    Send "{Blind}{Numpad4 up}"

    Sleep 50
    Send "{LAlt up}"

    Sleep 50
    Send "{LControl up}"
    return
}

; =========================
; ALTGR + 4 //LBLA
; =========================
else if (xpos >= 893 && xpos <= 974 && ypos >= 403 && ypos <= 419)
{
    Sleep 50
    Send "{LControl down}"

    Sleep 50
    Send "{LAlt down}"

    Sleep 50
    Send "{Blind}{Numpad4 down}"
    Sleep 50
    Send "{Blind}{Numpad4 up}"

    Sleep 50
    Send "{LAlt up}"

    Sleep 50
    Send "{LControl up}"
    return
}

; =========================
; ALTGR + 5 //TLA
; =========================
else if (xpos >= 1680 && xpos <= 1729 && ypos >= 381 && ypos <= 399)
{
    Sleep 50
    Send "{LControl down}"

    Sleep 50
    Send "{LAlt down}"

    Sleep 50
    Send "{Blind}{Numpad5 down}"
    Sleep 50
    Send "{Blind}{Numpad5 up}"

    Sleep 50
    Send "{LAlt up}"

    Sleep 50
    Send "{LControl up}"
    return
}

; =========================
; ALTGR + 6 //NTV
; =========================
else if (xpos >= 1504 && xpos <= 1559 && ypos >= 403 && ypos <= 419)
{
    Sleep 50
    Send "{LControl down}"

    Sleep 50
    Send "{LAlt down}"

    Sleep 50
    Send "{Blind}{Numpad6 down}"
    Sleep 50
    Send "{Blind}{Numpad6 up}"

    Sleep 50
    Send "{LAlt up}"

    Sleep 50
    Send "{LControl up}"
    return
}

; =========================
; ALTGR + 7 //NVI
; =========================
else if (xpos >= 1566 && xpos <= 1660 && ypos >= 401 && ypos <= 424)
{
    Sleep 50
    Send "{LControl down}"

    Sleep 50
    Send "{LAlt down}"

    Sleep 50
    Send "{Blind}{Numpad7 down}"
    Sleep 50
    Send "{Blind}{Numpad7 up}"

    Sleep 50
    Send "{LAlt up}"

    Sleep 50
    Send "{LControl up}"
    return
}

; =========================
; ALTGR + 8 //BAD
; =========================
else if (xpos >= 1012 && xpos <= 1056 && ypos >= 381 && ypos <= 400)
{
    Sleep 50
    Send "{LControl down}"

    Sleep 50
    Send "{LAlt down}"

    Sleep 50
    Send "{Blind}{Numpad8 down}"
    Sleep 50
    Send "{Blind}{Numpad8 up}"

    Sleep 50
    Send "{LAlt up}"

    Sleep 50
    Send "{LControl up}"
    return
}
; =========================
; CTRL + NUMPAD 9 //EUNSA
; =========================
else if (xpos >= 1073 && xpos <= 1150 && ypos >= 404 && ypos <= 421)
{
    Sleep 50

    ; Mantener CTRL presionado
    Send "{LControl down}"
    Sleep 50

    ; Presionar NUMPAD9
    Send "{Blind}{Numpad9 down}"
    Sleep 50
    Send "{Blind}{Numpad9 up}"

    Sleep 50

    ; Soltar CTRL
    Send "{LControl up}"
	return
}
; =========================
; CTRL + NUMPAD 8 //JERUSALEN 
; =========================
else if (xpos >= 1505 && xpos <= 1553 && ypos >= 379 && ypos <= 398)
{
    Sleep 50
    Send "{LControl down}"
    Sleep 50

    Send "{Blind}{Numpad8 down}"
    Sleep 50
    Send "{Blind}{Numpad8 up}"

    Sleep 50
    Send "{LControl up}"
	return
}

; =========================
; CTRL + NUMPAD 7 //SA
; =========================
else if (xpos >= 1636 && xpos <= 1673 && ypos >= 382 && ypos <= 399)
{
    Sleep 50
    Send "{LControl down}"
    Sleep 50

    Send "{Blind}{Numpad7 down}"
    Sleep 50
    Send "{Blind}{Numpad7 up}"

    Sleep 50
    Send "{LControl up}"
	return
}

; =========================
; CTRL + NUMPAD 6 //PSH
; =========================
else if (xpos >= 1729 && xpos <= 1814 && ypos >= 406 && ypos <= 420)
{
    Sleep 50
    Send "{LControl down}"
    Sleep 50

    Send "{Blind}{Numpad6 down}"
    Sleep 50
    Send "{Blind}{Numpad6 up}"

    Sleep 50
    Send "{LControl up}"
	return
}

; =========================
; CTRL + NUMPAD 5 //CAB
; =========================
else if (xpos >= 1402 && xpos <= 1444 && ypos >= 380 && ypos <= 394)
{
    Sleep 50
    Send "{LControl down}"
    Sleep 50

    Send "{Blind}{Numpad5 down}"
    Sleep 50
    Send "{Blind}{Numpad5 up}"

    Sleep 50
    Send "{LControl up}"	
	return
}

; =========================
; CTRL + NUMPAD 4 //KADOSH
; =========================
else if (xpos >= 1313 && xpos <= 1394 && ypos >= 379 && ypos <= 399)
{
    Sleep 50
    Send "{LControl down}"
    Sleep 50

    Send "{Blind}{Numpad4 down}"
    Sleep 50
    Send "{Blind}{Numpad4 up}"

    Sleep 50
    Send "{LControl up}"
	return
}

; =========================
; CTRL + NUMPAD 3 //BLS
; =========================
else if (xpos >= 1173 && xpos <= 1219 && ypos >= 384 && ypos <= 399)
{
    Sleep 50
    Send "{LControl down}"
    Sleep 50

    Send "{Blind}{Numpad3 down}"
    Sleep 50
    Send "{Blind}{Numpad3 up}"

    Sleep 50
    Send "{LControl up}"
	return
}

; =========================
; CTRL + NUMPAD 2 //NT AF
; =========================
else if (xpos >= 1559 && xpos <= 1628 && ypos >= 382 && ypos <= 394)
{
    Sleep 50
    Send "{LControl down}"
    Sleep 50

    Send "{Blind}{Numpad2 down}"
    Sleep 50
    Send "{Blind}{Numpad2 up}"

    Sleep 50
    Send "{LControl up}"
	return
}

; =========================
; CTRL + NUMPAD 1 //T. AMAT
; =========================
else if (xpos >= 1819 && xpos <= 1912 && ypos >= 400 && ypos <= 425)
{
    Sleep 50
    Send "{LControl down}"
    Sleep 50

    Send "{Blind}{Numpad1 down}"
    Sleep 50
    Send "{Blind}{Numpad1 up}"

    Sleep 50
    Send "{LControl up}"
	return
}
; =========================
; NUMPAD - //biblia
; =========================
else if (xpos >= 1555 && xpos <= 1586 && ypos >= 338 && ypos <= 368)
{
    Sleep 50
    Send "{Blind}{NumpadSub down}"
    Sleep 50
    Send "{Blind}{NumpadSub up}"

    return
}

; =========================
; NUMPAD + //strong
; =========================
else if (xpos >= 1610 && xpos <= 1642 && ypos >= 338 && ypos <= 370)
{
    Sleep 50
    Send "{Blind}{NumpadAdd down}"
    Sleep 50
    Send "{Blind}{NumpadAdd up}"

    if (!YaEjecutado)
    {
        YaEjecutado := true

        Sleep 50
        Send "{LControl down}"
        Sleep 50

        Send "{Blind}{t down}"
        Sleep 50
        Send "{Blind}{t up}"

        Sleep 50
        Send "{LControl up}"

        return
    }
    return
}
;======================
;ALT + 1 //ECR
;======================
else if (xpos >= 1307 && xpos <= 1364 && ypos >= 402 && ypos <= 421)
{
    Sleep 50
    Send "{LAlt down}"
    Sleep 50

    Send "{Blind}{Numpad1 down}"
    Sleep 50
    Send "{Blind}{Numpad1 up}"

    Sleep 50
    Send "{LAlt up}"
    return
}
;======================
;ALT + 2 //NC*
;======================
else if (xpos >= 880 && xpos <= 940 && ypos >= 378 && ypos <= 398)
{
    Sleep 50
    Send "{LAlt down}"
    Sleep 50

    Send "{Blind}{Numpad2 down}"
    Sleep 50
    Send "{Blind}{Numpad2 up}"

    Sleep 50
    Send "{LAlt up}"
    return
}

;======================
;ALT + 3 //NT PB
;======================
else if (xpos >= 947 && xpos <= 1007 && ypos >= 380 && ypos <= 398)
{
    Sleep 50
    Send "{LAlt down}"
    Sleep 50

    Send "{Blind}{Numpad3 down}"
    Sleep 50
    Send "{Blind}{Numpad3 up}"

    Sleep 50
    Send "{LAlt up}"
    return
}
;======================
;ALT + 5 // BTX
;======================
else if (xpos >= 1258 && xpos <= 1302 && ypos >= 403 && ypos <= 423)
{
    Sleep 50
    Send "{LAlt down}"
    Sleep 50

    Send "{Blind}{Numpad5 down}"
    Sleep 50
    Send "{Blind}{Numpad5 up}"

    Sleep 50
    Send "{LAlt up}"
    return
}

;======================
;ALT + 4 //JUNEMANN
;======================
else if (xpos >= 1066 && xpos <= 1173 && ypos >= 380 && ypos <= 398)
{
    Sleep 50
    Send "{LAlt down}"
    Sleep 50

    Send "{Blind}{Numpad4 down}"
    Sleep 50
    Send "{Blind}{Numpad4 up}"

    Sleep 50
    Send "{LAlt up}"
    return
}

;======================
;ALT + 6 // BLA
;======================
else if (xpos >= 1153 && xpos <= 1240 && ypos >= 403 && ypos <= 419)
{
    Sleep 50
    Send "{LAlt down}"
    Sleep 50

    Send "{Blind}{Numpad6 down}"
    Sleep 50
    Send "{Blind}{Numpad6 up}"

    Sleep 50
    Send "{LAlt up}"
    return
}

;======================
;ALT + 7 // LPD
;======================
else if (xpos >= 1435 && xpos <= 1498 && ypos >= 403 && ypos <= 423)
{
    Sleep 50
    Send "{LAlt down}"
    Sleep 50

    Send "{Blind}{Numpad7 down}"
    Sleep 50
    Send "{Blind}{Numpad7 up}"

    Sleep 50
    Send "{LAlt up}"
    return
}

;======================
;ALT + 8 // COMPARAR
;======================
else if (xpos >= 1731 && xpos <= 1825 && ypos >= 380 && ypos <= 399)
{
    Sleep 50
    Send "{LAlt down}"
    Sleep 50

    Send "{Blind}{Numpad8 down}"
    Sleep 50
    Send "{Blind}{Numpad8 up}"

    Sleep 50
    Send "{LAlt up}"
    return
}

}
return
}