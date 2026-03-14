/**
 * deej_udp.h
 * Helper para enviar paquetes UDP en formato DEEJ desde ESPHome lambdas.
 * Incluido automáticamente por el YAML via "includes: deej_udp.h"
 */

#pragma once
#include <WiFiUdp.h>

static WiFiUDP _deej_udp;
static uint16_t _deej_port = 16990;
static const char* _deej_host = "%%HOST_IP%%";  // reemplazado por el configurator

void deej_udp_begin(uint16_t port) {
  _deej_port = port;
  _deej_udp.begin(port);
}

// Llamada desde cualquier on_value lambda en el YAML
// Lee los IDs de ESPHome directamente
void deej_send() {
  if (WiFi.status() != WL_CONNECTED) return;

  // Leer valores actuales de cada sensor/componente
  float s0  = id(slider_0).state;
  float s1  = id(slider_1).state;
  float s2  = id(slider_2).state;
  float enc = id(mic_volume).state;
  bool muted = id(mute_switch).state;

  int s0i  = constrain((int)s0,  0, 1023);
  int s1i  = constrain((int)s1,  0, 1023);
  int s2i  = constrain((int)s2,  0, 1023);
  int enci = constrain((int)enc, 0, 1023);
  int muti = muted ? 1023 : 0;

  char msg[64];
  snprintf(msg, sizeof(msg), "%d|%d|%d|%d|%d\n",
           s0i, s1i, s2i, enci, muti);

  _deej_udp.beginPacket(_deej_host, _deej_port);
  _deej_udp.print(msg);
  _deej_udp.endPacket();
}
