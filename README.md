# Open EV

Open EV Bench Kit je odprta razvojna platforma za učenje, prototipiranje in testiranje osnovne arhitekture električnega vozila. Projekt je usmerjen predvsem v električna delovna, utility in off-highway vozila, kjer je pomembna komunikacija med VCU, BMS, inverterjem, vhodnimi signali, diagnostiko in uporabniškim vmesnikom.

Projekt trenutno ni namenjen neposredni uporabi v pravem vozilu. To ni safety-certified controller, ampak razvojna in učna platforma za razumevanje EV arhitekture, CAN komunikacije, VCU state machine logike, fault handlinga in simulacije pogonskega sistema.

## Osnovna ideja

Cilj prve verzije je narediti namizni EV sistem:

```text
[Pedal + stikala + tipke]
          ↓
[STM32 Nucleo kot VCU]
          ↓ CAN
[PC: dashboard + fake BMS + fake inverter + CAN logger]
```

VCU bo realen mikrokontroler s pravo embedded C kodo. BMS in inverter bosta na začetku simulirana na računalniku v Pythonu. Tako lahko razvijamo logiko vozila brez prave visokonapetostne baterije, inverterja ali motorja.

## Dolgoročna vizija

Dolgoročno projekt služi kot osnova za razumevanje in razvoj elektronike električnega utility/off-highway vozila, na primer električnega delovnega vozila za kmetijstvo. Takšno vozilo bi lahko kasneje služilo kot mobilna energetska in logistična platforma za prevoz orodja, napajanje električnega orodja, modularne priključke in dodatne funkcije.

Prvi cilj pa ni izdelava celotnega vozila, ampak razvoj osnovne elektronike, programske arhitekture in testnega okolja.

## Prva verzija sistema

Prva verzija mora omogočati:

* branje pedala za gas,
* branje ignition stikala,
* branje brake stikala,
* branje forward/reverse izbire,
* branje emergency stop tipke,
* osnovno VCU state machine logiko,
* osnovno precharge/contactors simulacijo,
* pošiljanje torque request sporočila po CAN,
* sprejemanje fake BMS podatkov,
* sprejemanje fake inverter podatkov,
* zaznavanje napak,
* prikaz stanja na PC dashboardu,
* logiranje CAN podatkov.

## Osnovna VCU stanja

Prva verzija uporablja naslednja stanja:

```text
OFF
PRECHARGE
READY
DRIVE
FAULT
```

Kasneje se lahko dodajo še:

```text
INIT
LIMITED_POWER
CHARGING
SERVICE
```

## Osnovna logika

```text
Ignition OFF → OFF

Ignition ON + BMS OK + inverter OK + E-stop OK + pedal = 0 %
→ PRECHARGE

Precharge OK
→ READY

Forward/reverse selected + pedal valid + no fault
→ DRIVE

BMS fault / inverter fault / CAN timeout / pedal fault / E-stop
→ FAULT
```

## Fake BMS

Fake BMS je Python program na računalniku, ki periodično pošilja CAN podatke VCU-ju.

Primer podatkov:

```text
pack voltage
pack current
SOC
max discharge current
max charge current
battery temperature
BMS status
BMS fault code
contactor allowed
```

Za začetek so vrednosti lahko konstantne. Kasneje se lahko dodajo praznjenje baterije, temperaturni limiti, derating in fault scenariji.

## Fake inverter

Fake inverter je Python program na računalniku, ki sprejema ukaze iz VCU-ja:

```text
inverter enable
torque request
direction
```

In pošilja nazaj:

```text
motor rpm
DC current
motor temperature
inverter temperature
inverter status
fault code
```

Za začetek je model zelo enostaven:

```text
večji torque request → večji rpm/current
ko torque request pade → rpm počasi pade
večji current → temperatura počasi raste
```

Kasneje se lahko doda bolj realen model:

```text
J * dω/dt = Tmotor - Tload - Bω
```

## CAN sporočila za prvo verzijo

```text
0x100 VCU_Command
- inverter_enable
- direction
- torque_request
- drive_state
```

```text
0x200 Inverter_Status
- motor_rpm
- dc_current
- inverter_temp
- motor_temp
- status
- fault_code
```

```text
0x300 BMS_Status
- pack_voltage
- pack_current
- SOC
- battery_temp
- status
- fault_code
```

```text
0x400 VCU_Status
- VCU_state
- pedal_percent
- brake
- direction
- fault_code
```

## Razvojne faze

### Faza 1: VCU brez CAN

Najprej se razvije osnovna logika na mikrokontrolerju brez CAN komunikacije.

Cilj:

* branje pedala,
* branje stikal,
* debounce,
* osnovna state machine,
* fault handling,
* UART/USB debug izpis.

### Faza 2: CAN komunikacija

Doda se CAN transceiver in USB-to-CAN adapter.

Cilj:

* VCU pošilja status po CAN,
* PC bere CAN frame-e,
* SavvyCAN prikaže sporočila,
* VCU sprejema fake BMS/inverter sporočila.

### Faza 3: Fake BMS + fake inverter

Na računalniku se razvijeta simulirana modula v Pythonu.

Cilj:

* fake BMS pošilja baterijske podatke,
* fake inverter sprejema torque request,
* fake inverter vrača rpm/current/temp,
* VCU se glede na podatke odloča, ali gre v READY, DRIVE ali FAULT.

### Faza 4: Dashboard

Na PC-ju se naredi osnovni dashboard.

Prikazuje:

```text
VCU state
pedal position
torque request
direction
battery voltage
SOC
motor rpm
current
power
fault code
```

### Faza 5: Fault injection

Doda se možnost testiranja napak:

```text
BMS fault
inverter fault
CAN timeout
pedal fault
brake + throttle conflict
undervoltage
overtemperature
E-stop
```

Cilj je, da VCU pravilno preide v FAULT.

### Faza 6: Simulink

Ko osnovna Python simulacija deluje, se lahko doda Simulink model za:

* dinamiko vozila,
* motorni model,
* porabo energije,
* baterijski model,
* termični model,
* HIL/SIL testiranje.

## Prvi konkreten milestone

Prvi uspešen milestone je:

```text
Ko vklopim ignition, VCU preveri fake BMS in fake inverter, gre v READY,
ob pritisku pedala pošlje torque request po CAN,
fake inverter vrne rpm/current/temp,
dashboard pa vse prikazuje.
Če sprožim fault, VCU gre v FAULT.
```

To je prva realna verzija projekta.
