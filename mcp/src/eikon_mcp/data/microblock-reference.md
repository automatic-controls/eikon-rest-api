# EIKON microblock reference

Generated from the EIKON LogicBuilder script-plugin microblock reference.
Use these type IDs with `POST /v1/microblocks` (REST) or `eikon_add_microblock` (MCP).

Property names are the lower-case external names accepted by EIKON when setting microblock properties; use `eikon_get_microblock` on an existing microblock to see its current values.

Availability depends on the EIKON license, application, and control program type. The API's `/v1/types` endpoint is authoritative for the current program.

## Index

| Type | Microblock | Properties |
|---|---|---|
| `abs` | Absolute Value | 1 |
| `add` | Add | 1 |
| `add3` | Add 3 | 1 |
| `add4` | Add 4 | 1 |
| `addp` | Add Constant to Variable | 5 |
| `baf` | Airflow Control | 50 |
| `consta` | Analog Constant | 2 |
| `gai` | Analog Network Input | 11 |
| `gai2` | Analog Network Input 2 | 14 |
| `ano` | Analog Network Output | 10 |
| `ano2` | Analog Network Output 2 | 10 |
| `para` | Analog Parameter | 5 |
| `asvi` | Analog Sensed Value Input | 46 |
| `stata` | Analog Status | 4 |
| `atd` | Analog to Digital Converter | 1 |
| `bat` | Analog Trend | 9 |
| `bat2` | Analog Trend with Sample Trigger | 8 |
| `wirela` | Analog Wire Lock | 13 |
| `and` | AND | 1 |
| `and3` | AND | 1 |
| `and4` | AND | 1 |
| `and5` | AND | 1 |
| `avg` | Average | 1 |
| `pollavg` | Average Analog | 11 |
| `event` | BACnet Alarm | 25 |
| `bai` | BACnet Analog Input | 39 |
| `bao` | BACnet Analog Output | 38 |
| `bavp` | BACnet Analog Value Parameter | 29 |
| `bavs` | BACnet Analog Value Status | 28 |
| `bbi` | BACnet Binary Input | 33 |
| `bbo` | BACnet Binary Output | 21 |
| `bbvp` | BACnet Binary Value Parameter | 26 |
| `bbvs` | BACnet Binary Value Status | 26 |
| `byp` | BACnet Bypass Control | 42 |
| `collector` | BACnet Collector | 8 |
| `mbacc` | BACnet Modeled Accumulator | 107 |
| `mbai` | BACnet Modeled Analog Input | 109 |
| `mbao` | BACnet Modeled Analog Output | 111 |
| `mbav` | BACnet Modeled Analog Value | 97 |
| `mbbi` | BACnet Modeled Binary Input | 97 |
| `mbbo` | BACnet Modeled Binary Output | 113 |
| `mbbv` | BACnet Modeled Binary Value | 107 |
| `mbcal` | BACnet Modeled Calendar | 24 |
| `mbdev` | BACnet Modeled Device | 151 |
| `mbee` | BACnet Modeled Event Enrollment | 54 |
| `mbfil` | BACnet Modeled file | 36 |
| `mbgrp` | BACnet Modeled group | 20 |
| `mbloop` | BACnet Modeled loop | 129 |
| `mbmsi` | BACnet Modeled Multi-State Input | 87 |
| `mbmso` | BACnet Modeled Multi-State Output | 88 |
| `mbmsv` | BACnet Modeled Multi-State Value | 93 |
| `mbnc` | BACnet Modeled Notification Class | 30 |
| `mbprg` | BACnet Modeled Program | 50 |
| `mbpc` | BACnet Modeled Pulse Converter | 103 |
| `mbsched` | BACnet Modeled Schedule | 54 |
| `mbtrend` | BACnet Modeled Trend | 110 |
| `bmsvp` | BACnet Multi-State Value Parameter | 23 |
| `bmsvpx2` | BACnet Multi-State Value Parameter - 20 States | 23 |
| `bmsvs` | BACnet Multi-State Value Status | 22 |
| `bmsvsx2` | BACnet Multi-State Value Status - 20 States | 22 |
| `bpd` | BACnet Pressure Dependent Control | 47 |
| `provider` | BACnet Provider | 9 |
| `bclock` | BACnet Time Clock | 29 |
| `btloclock` | BACnet Time Clock with TLO | 29 |
| `bspt` | BACnet Zone Setpoint With Learning Adaptive Optimal Start | 117 |
| `bpid` | BACnetPID | 38 |
| `constb` | Binary Constant | 5 |
| `gbi` | Binary Network Input | 12 |
| `gbi2` | Binary Network Input 2 | 15 |
| `bno` | Binary Network Output | 10 |
| `bno2` | Binary Network Output 2 | 10 |
| `parb` | Binary Parameter | 9 |
| `bsvi` | Binary Sensed Value Input | 47 |
| `statb` | Binary Status | 6 |
| `chs` | Change Sign | 1 |
| `dutyp` | Constant Duty Cycle | 6 |
| `hilimp` | Constant High Limit | 5 |
| `hiselp` | Constant High Signal Selector | 5 |
| `lolimp` | Constant Low Limit | 5 |
| `loselp` | Constant Low Signal Selector | 5 |
| `cos` | Cosine | 1 |
| `delbrk` | Delay On Break | 5 |
| `delmak` | Delay On Make | 5 |
| `mbdevalias` | Device Alias | 3 |
| `dewp` | Dewpoint Temperature Calculator | 1 |
| `dta` | Digital to Analog Converter | 1 |
| `bdt` | Digital Trend | 11 |
| `bdt2` | Digital Trend with Sample Trigger | 10 |
| `wireld` | Digital Wire Lock | 12 |
| `div` | Divide | 1 |
| `divp` | Divide Variable by Constant | 5 |
| `proof` | DO/DI Proof | 6 |
| `enth` | Enthalpy Calculator | 1 |
| `xor` | Exclusive Or | 1 |
| `exp` | Exponent | 1 |
| `bfm` | Floating Motor | 43 |
| `syssta` | Get System Status | 4 |
| `sysvar` | Get System Variable | 4 |
| `peak2` | High Peak Recorder | 3 |
| `hist2` | History Recorder | 4 |
| `integ` | Integrator | 6 |
| `ffsr` | Latch | 4 |
| `ldstby` | Lead/Standby | 8 |
| `ratio` | Linear Converter | 8 |
| `ratiov` | Linear Converter for Variable Inputs | 1 |
| `log` | Log | 1 |
| `lstat` | LogiStat Zone Sensor | 37 |
| `valy2` | Low Peak Recorder | 3 |
| `maxon` | Maximum "On" Timer | 5 |
| `pollmax` | Maximum Analog | 11 |
| `pollmin` | Minimum Analog | 11 |
| `moo` | Minimum On/Off Timer | 6 |
| `modp` | Modulo Divide by Constant | 5 |
| `mod` | Modulus | 1 |
| `bmsclock` | Multi-state BACnet Time Clock | 26 |
| `mul` | Multiply | 1 |
| `mulp` | Multiply Constant Times Variable | 5 |
| `ln` | Natural Log | 1 |
| `not` | Not | 1 |
| `ocl` | OCL | 70 |
| `or` | Or | 1 |
| `or3` | Or | 1 |
| `or4` | Or | 1 |
| `or5` | Or | 1 |
| `pid2da` | PID-Direct Acting | 10 |
| `pid2ra` | PID-Reverse Acting | 10 |
| `prime` | Prime Variable | 1 |
| `bpta` | Pulse to Analog Input | 40 |
| `bpwm` | Pulse-Width Output | 41 |
| `slew` | Ramp Up/Down Control | 9 |
| `rnd` | Round Up/Down | 1 |
| `rs` | RS Zone Sensor | 47 |
| `rsf` | RS Zone Sensor with Fan Control | 77 |
| `rt` | Runtime Accumulation | 6 |
| `setrt` | Runtime Monitor | 5 |
| `snb` | Sensor Binder | 24 |
| `setclr` | Set Color | 3 |
| `setcl` | Set Color if True | 3 |
| `opt` | Setpoint Optimization | 11 |
| `sin` | Sine | 1 |
| `sqrt` | Square Root | 1 |
| `sub` | Subtract | 1 |
| `subp` | Subtract Constant from Variable | 5 |
| `srss2` | Sunrise Sunset | 11 |
| `sw` | Switch | 1 |
| `swpno` | Switch-NC to Constant | 5 |
| `swpnc` | Switch-NC to Variable | 5 |
| `tan` | Tangent | 1 |
| `text` | Text | 4 |
| `constt` | Time Constant | 2 |
| `part` | Time Parameter | 5 |
| `statt` | Time Status | 3 |
| `btlo` | Timed Local Override | 41 |
| `fft` | Toggle | 4 |
| `polltot` | Total Analog | 11 |
| `ifltp` | True if < Constant | 6 |
| `iflt` | True if < Variable | 5 |
| `ifeqp` | True if = Constant | 5 |
| `ifeq` | True if = Variable | 4 |
| `ifgtp` | True if > Constant | 6 |
| `ifgt` | True if > Variable | 5 |
| `tstclr` | True if Color = | 14 |
| `trn` | Truncate | 1 |
| `flow` | U-Line Airflow Control | 87 |
| `udcntr` | Up/Down Counter | 3 |
| `duty` | Variable Duty Cycle | 5 |
| `hilim` | Variable High Limit | 1 |
| `hisel` | Variable High Signal Selector | 1 |
| `lolim` | Variable Low Limit | 1 |
| `losel` | Variable Low Signal Selector | 1 |
| `ver` | Version | 2 |
| `wetb` | Wet Bulb Temperature Calculator | 1 |
| `zone` | Zone Controller | 6 |
| `setpt` | Zone Setpoint | 18 |
| `setptf` | Zone Setpoint - Plus | 24 |
| `setp1f` | Zone Setpoint - Plus with Learning Adaptive Optimal Start | 32 |
| `setptd` | Zone Setpoint With Demand | 24 |
| `setp1d` | Zone Setpoint With Demand and Learning Adaptive Optimal Start | 32 |
| `setp1` | Zone Setpoint with Learning Adaptive Optimal Start | 26 |

## Details

### A

#### Absolute Value

- Type: `abs`
- Properties: `reference name`

#### Add

- Type: `add`
- Properties: `reference name`

#### Add 3

- Type: `add3`
- Properties: `reference name`

#### Add 4

- Type: `add4`
- Properties: `reference name`

#### Add Constant to Variable

- Type: `addp`
- Properties: `constant`, `editing privilege`, `property page text`, `reference name`, `show property page text`

#### Airflow Control

- Type: `baf`
- Properties: `actual flow`, `alarm requires acknowledge`, `alarm text`, `allocate memory for`, `auxiliary heat min airflow`, `category`, `cooling max airflow`, `cov increment`, `critical`, `damper`, `damper motor travel time`, `damper position`, `dead band`, `delay seconds`, `direction`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `fault enabled`, `flow input description`, `flow input display name`, `flow input object id is preset`, `flow input object id number`, `flow measurement units`, `flow tab description`, `flow tab object id is preset`, `flow tab object id number`, `heating max airflow`, `high limit`, `high limit enable`, `input resolution`, `keep historical trends for`, `low limit`, `low limit enable`, `network visible`, `occupied min airflow`, `potential alarm source`, `primary use`, `property page text`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `sensor`, `show property page text`, `template`, `unoccupied min airflow`, `use supply air for heating when heat mode is on`

#### Analog Constant

- Type: `consta`
- Properties: `present value`, `reference name`

#### Analog Network Input

- Type: `gai`
- Properties: `address`, `communications enabled`, `default value`, `display name`, `display resolution`, `editable address`, `editing privilege`, `reference name`, `refresh time`, `show property page text`, `simulation value`

#### Analog Network Input 2

- Type: `gai2`
- Properties: `address`, `communications enabled`, `default value`, `display name`, `display resolution`, `editable address`, `editable secondary address`, `editing privilege`, `reference name`, `refresh time`, `secondary address`, `show property page text`, `simulation value`, `valid`

#### Analog Network Output

- Type: `ano`
- Properties: `address`, `communications enabled`, `cov increment`, `display name`, `display resolution`, `editable address`, `editing privilege`, `reference name`, `refresh time`, `show property page text`

#### Analog Network Output 2

- Type: `ano2`
- Properties: `address`, `communications enabled`, `cov increment`, `display name`, `display resolution`, `editable address`, `editing privilege`, `reference name`, `refresh time`, `show property page text`

#### Analog Parameter

- Type: `para`
- Properties: `default value`, `editing privilege`, `property page text`, `reference name`, `show property page text`

#### Analog Sensed Value Input

- Type: `asvi`
- Properties: `1 - enable`, `2 - enable`, `3 - enable`, `4 - enable`, `5 - enable`, `alarm display`, `alarm requires acknowledge`, `alarm text`, `allocate memory for`, `category`, `combination algorithm`, `cov increment`, `critical`, `dead band`, `delay seconds`, `description`, `diagnostics display`, `display name`, `display order`, `display source`, `editing privilege`, `enable trend historian`, `enable trend log`, `fault enabled`, `high limit enable`, `home display`, `information display`, `keep historical trends for`, `low limit enable`, `maintenance display`, `network visible`, `potential alarm source`, `reference name`, `resolution`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `show property page text`, `simulation value`, `tagged type`, `template`, `units`, `use defaults`, `user defined screen`, `valid`

#### Analog Status

- Type: `stata`
- Properties: `display resolution`, `property page text`, `reference name`, `show property page text`

#### Analog to Digital Converter

- Type: `atd`
- Properties: `reference name`

#### Analog Trend

- Type: `bat`
- Properties: `allocate memory for`, `description`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `keep historical trends for`, `reference name`, `sample every`

#### Analog Trend with Sample Trigger

- Type: `bat2`
- Properties: `allocate memory for`, `description`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `keep historical trends for`, `reference name`

#### Analog Wire Lock

- Type: `wirela`
- Properties: `begin date`, `begin time`, `dated`, `display name`, `display resolution`, `editing privilege`, `enable`, `end date`, `end time`, `locked value`, `property page text`, `reference name`, `show property page text`

#### AND

- Type: `and`
- Properties: `reference name`

#### AND

- Type: `and3`
- Properties: `reference name`

#### AND

- Type: `and4`
- Properties: `reference name`

#### AND

- Type: `and5`
- Properties: `reference name`

#### Average

- Type: `avg`
- Properties: `reference name`

#### Average Analog

- Type: `pollavg`
- Properties: `communications enabled`, `default value`, `display name`, `display resolution`, `editing privilege`, `property page text`, `reference name`, `refresh time`, `show property page text`, `simulation value`, `valid`

### B

#### BACnet Alarm

- Type: `event`
- Properties: `active text`, `alarm enable`, `alarm requires acknowledge`, `alarm text`, `category`, `critical`, `delay seconds`, `description`, `display name`, `editing privilege`, `fault enabled`, `inactive text`, `minimum off time`, `minimum on time`, `network visible`, `object id is preset`, `object id number`, `potential alarm source`, `property page text`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `show property page text`, `template`

#### BACnet Analog Input

- Type: `bai`
- Properties: `alarm requires acknowledge`, `alarm text`, `allocate memory for`, `category`, `cov increment`, `critical`, `dead band`, `delay seconds`, `description`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `expander`, `fault enabled`, `high limit`, `high limit enable`, `input number`, `input resolution`, `input type`, `keep historical trends for`, `low limit`, `low limit enable`, `maximum`, `minimum`, `network visible`, `object id is preset`, `object id number`, `potential alarm source`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `sensor type`, `show property page text`, `simulation value`, `template`, `units`

#### BACnet Analog Output

- Type: `bao`
- Properties: `actuator type`, `alarm requires acknowledge`, `alarm text`, `allocate memory for`, `category`, `cov increment`, `critical`, `dead band`, `delay seconds`, `description`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `expander`, `fault enabled`, `high limit`, `high limit enable`, `keep historical trends for`, `low limit`, `low limit enable`, `maximum value`, `minimum value`, `network visible`, `object id is preset`, `object id number`, `output number`, `output type`, `potential alarm source`, `reference name`, `resolution`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `show property page text`, `template`, `units`

#### BACnet Analog Value Parameter

- Type: `bavp`
- Properties: `alarm requires acknowledge`, `alarm text`, `category`, `cov increment`, `critical`, `critical value`, `dead band`, `default value`, `delay seconds`, `description`, `display name`, `editing privilege`, `fault enabled`, `high limit`, `high limit enable`, `low limit`, `low limit enable`, `network visible`, `object id is preset`, `object id number`, `potential alarm source`, `property page text`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `show property page text`, `template`, `units`

#### BACnet Analog Value Status

- Type: `bavs`
- Properties: `alarm requires acknowledge`, `alarm text`, `category`, `cov increment`, `critical`, `dead band`, `delay seconds`, `description`, `display name`, `display resolution`, `editing privilege`, `fault enabled`, `high limit`, `high limit enable`, `low limit`, `low limit enable`, `network visible`, `object id is preset`, `object id number`, `potential alarm source`, `property page text`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `show property page text`, `template`, `units`

#### BACnet Binary Input

- Type: `bbi`
- Properties: `active text`, `alarm enabled`, `alarm requires acknowledge`, `alarm state`, `alarm text`, `allocate memory for`, `category`, `critical`, `delay seconds`, `description`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `expander`, `fault enabled`, `inactive text`, `input number`, `input type`, `keep historical trends for`, `network visible`, `object id is preset`, `object id number`, `polarity`, `potential alarm source`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `show property page text`, `simulation value`, `template`

#### BACnet Binary Output

- Type: `bbo`
- Properties: `active text`, `allocate memory for`, `description`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `expander`, `inactive text`, `keep historical trends for`, `minimum off time`, `minimum on time`, `network visible`, `object id is preset`, `object id number`, `output number`, `output type`, `polarity`, `reference name`, `sample every`, `show property page text`

#### BACnet Binary Value Parameter

- Type: `bbvp`
- Properties: `active text`, `alarm enable`, `alarm requires acknowledge`, `alarm text`, `category`, `critical`, `default value`, `delay seconds`, `description`, `display name`, `editing privilege`, `fault enabled`, `inactive text`, `minimum off time`, `minimum on time`, `network visible`, `object id is preset`, `object id number`, `potential alarm source`, `property page text`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `show property page text`, `template`

#### BACnet Binary Value Status

- Type: `bbvs`
- Properties: `active text`, `alarm enable`, `alarm requires acknowledge`, `alarm state`, `alarm text`, `category`, `critical`, `delay seconds`, `description`, `display name`, `editing privilege`, `fault enabled`, `inactive text`, `minimum off time`, `minimum on time`, `network visible`, `object id is preset`, `object id number`, `potential alarm source`, `property page text`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `show property page text`, `template`

#### BACnet Bypass Control

- Type: `byp`
- Properties: `alarm requires acknowledge`, `alarm text`, `allocate memory for`, `byp input object id is preset`, `byp input object id number`, `byp tab object id is preset`, `byp tab object id number`, `category`, `cov increment`, `critical`, `dead band`, `delay seconds`, `direction`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `fault enabled`, `high limit`, `high limit enable`, `keep historical trends for`, `lat pressure setpoint`, `low limit`, `low limit enable`, `network visible`, `potential alarm source`, `pressure sensor cal`, `property page text`, `raw sensor value`, `reference name`, `resolution`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `show property page text`, `static pressure input description`, `static pressure input display name`, `static pressure setpoint`, `template`, `units`, `zero cal offset`

#### BACnet Collector

- Type: `collector`
- Properties: `application instance`, `application type`, `feedback update time`, `input expiration time`, `name`, `number of providers`, `reference name`, `show property page text`

#### BACnet Modeled Accumulator

- Type: `mbacc`
- Properties: `acked transitions - editable`, `acked transitions - present`, `acked transitions - read from field`, `acked transitions - write to field`, `controller type - editable`, `controller type - present`, `controller type - read from field`, `controller type - write to field`, `description`, `device alias`, `display name`, `editing privilege`, `event enable - editable`, `event enable - present`, `event enable - read from field`, `event enable - write to field`, `event state - editable`, `event state - read from field`, `event state - write to field`, `event time stamps - editable`, `event time stamps - present`, `event time stamps - read from field`, `event time stamps - write to field`, `high limit - editable`, `high limit - present`, `high limit - read from field`, `high limit - write to field`, `limit enable - editable`, `limit enable - present`, `limit enable - read from field`, `limit enable - write to field`, `limit monitoring interval - editable`, `limit monitoring interval - present`, `limit monitoring interval - read from field`, `limit monitoring interval - write to field`, `logging object - editable`, `logging object - present`, `logging object - read from field`, `logging object - write to field`, `logging record - editable`, `logging record - present`, `logging record - read from field`, `logging record - write to field`, `low limit - editable`, `low limit - present`, `low limit - read from field`, `low limit - write to field`, `max pres value - editable`, `max pres value - read from field`, `max pres value - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notify type - editable`, `notify type - present`, `notify type - read from field`, `notify type - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `prescale - editable`, `prescale - present`, `prescale - read from field`, `prescale - write to field`, `present value - editable`, `present value - read from field`, `present value - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `reliability - editable`, `reliability - present`, `reliability - read from field`, `reliability - write to field`, `scale - editable`, `scale - read from field`, `scale - write to field`, `show property page text`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`, `time delay - editable`, `time delay - present`, `time delay - read from field`, `time delay - write to field`, `units - editable`, `units - read from field`, `units - write to field`, `value before change - editable`, `value before change - present`, `value before change - read from field`, `value before change - write to field`, `value change time - editable`, `value change time - present`, `value change time - read from field`, `value change time - write to field`, `value set - editable`, `value set - present`, `value set - read from field`, `value set - write to field`

#### BACnet Modeled Analog Input

- Type: `mbai`
- Properties: `acked transitions - present`, `alarm text`, `category`, `controller type - editable`, `controller type - present`, `controller type - read from field`, `controller type - write to field`, `cov increment - editable`, `cov increment - present`, `cov increment - read from field`, `cov increment - write to field`, `critical`, `deadband - editable`, `deadband - present`, `deadband - read from field`, `deadband - write to field`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `event enable - present`, `event state - editable`, `event state - read from field`, `event state - write to field`, `event time stamps - present`, `high limit - editable`, `high limit - present`, `high limit - read from field`, `high limit - write to field`, `high limit enabled - editable`, `high limit enabled - read from field`, `high limit enabled - write to field`, `limit enable - present`, `low limit - editable`, `low limit - present`, `low limit - read from field`, `low limit - write to field`, `low limit enabled - editable`, `low limit enabled - read from field`, `low limit enabled - write to field`, `max present value - editable`, `max present value - present`, `max present value - read from field`, `max present value - write to field`, `min present value - editable`, `min present value - present`, `min present value - read from field`, `min present value - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notify type - editable`, `notify type - present`, `notify type - read from field`, `notify type - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `potential alarm source`, `present value - editable`, `present value - read from field`, `present value - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `reliability - present`, `reliability - read from field`, `resolution - editable`, `resolution - present`, `resolution - read from field`, `resolution - write to field`, `return text`, `show property page text`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`, `template`, `time delay - editable`, `time delay - present`, `time delay - read from field`, `time delay - write to field`, `to-fault - editable`, `to-fault - read from field`, `to-fault - write to field`, `to-normal - editable`, `to-normal - read from field`, `to-normal - write to field`, `to-offnormal - editable`, `to-offnormal - read from field`, `to-offnormal - write to field`, `units`, `units - editable`, `units - read from field`, `units - write to field`, `update interval - editable`, `update interval - present`, `update interval - read from field`, `update interval - write to field`

#### BACnet Modeled Analog Output

- Type: `mbao`
- Properties: `acked transitions - present`, `alarm text`, `category`, `controller type - editable`, `controller type - present`, `controller type - read from field`, `controller type - write to field`, `cov increment - editable`, `cov increment - present`, `cov increment - read from field`, `cov increment - write to field`, `critical`, `deadband - editable`, `deadband - present`, `deadband - read from field`, `deadband - write to field`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `event enable - present`, `event state - editable`, `event state - read from field`, `event state - write to field`, `event time stamps - present`, `high limit - editable`, `high limit - present`, `high limit - read from field`, `high limit - write to field`, `high limit enabled - editable`, `high limit enabled - read from field`, `high limit enabled - write to field`, `limit enable - present`, `low limit - editable`, `low limit - present`, `low limit - read from field`, `low limit - write to field`, `low limit enabled - editable`, `low limit enabled - read from field`, `low limit enabled - write to field`, `max present value - editable`, `max present value - present`, `max present value - read from field`, `max present value - write to field`, `min present value - editable`, `min present value - present`, `min present value - read from field`, `min present value - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notify type - editable`, `notify type - present`, `notify type - read from field`, `notify type - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `potential alarm source`, `present value - editable`, `present value - read from field`, `present value - write to field`, `priority array - editable`, `priority array - read from field`, `priority array - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `reliability - present`, `reliability - read from field`, `relinquish default - editable`, `relinquish default - read from field`, `relinquish default - write to field`, `resolution - editable`, `resolution - present`, `resolution - read from field`, `resolution - write to field`, `return text`, `show property page text`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`, `template`, `time delay - editable`, `time delay - present`, `time delay - read from field`, `time delay - write to field`, `to-fault - editable`, `to-fault - read from field`, `to-fault - write to field`, `to-normal - editable`, `to-normal - read from field`, `to-normal - write to field`, `to-offnormal - editable`, `to-offnormal - read from field`, `to-offnormal - write to field`, `units`, `units - editable`, `units - read from field`, `units - write to field`

#### BACnet Modeled Analog Value

- Type: `mbav`
- Properties: `acked transitions - present`, `alarm text`, `category`, `cov increment - editable`, `cov increment - present`, `cov increment - read from field`, `cov increment - write to field`, `critical`, `deadband - editable`, `deadband - present`, `deadband - read from field`, `deadband - write to field`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `event enable - present`, `event state - editable`, `event state - read from field`, `event state - write to field`, `event time stamps - present`, `high limit - editable`, `high limit - present`, `high limit - read from field`, `high limit - write to field`, `high limit enabled - editable`, `high limit enabled - read from field`, `high limit enabled - write to field`, `limit enable - present`, `low limit - editable`, `low limit - present`, `low limit - read from field`, `low limit - write to field`, `low limit enabled - editable`, `low limit enabled - read from field`, `low limit enabled - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notify type - editable`, `notify type - present`, `notify type - read from field`, `notify type - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `potential alarm source`, `present value - editable`, `present value - read from field`, `present value - write to field`, `priority array - editable`, `priority array - present`, `priority array - read from field`, `priority array - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `reliability - present`, `reliability - read from field`, `relinquish default - editable`, `relinquish default - present`, `relinquish default - read from field`, `relinquish default - write to field`, `return text`, `show property page text`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`, `template`, `time delay - editable`, `time delay - present`, `time delay - read from field`, `time delay - write to field`, `to-fault - editable`, `to-fault - read from field`, `to-fault - write to field`, `to-normal - editable`, `to-normal - read from field`, `to-normal - write to field`, `to-offnormal - editable`, `to-offnormal - read from field`, `to-offnormal - write to field`, `units`, `units - editable`, `units - read from field`, `units - write to field`

#### BACnet Modeled Binary Input

- Type: `mbbi`
- Properties: `acked transitions - present`, `active text`, `active text - editable`, `active text - present`, `active text - read from field`, `active text - write to field`, `alarm text`, `alarm value - editable`, `alarm value - present`, `alarm value - read from field`, `alarm value - write to field`, `category`, `change of state count - editable`, `change of state count - present`, `change of state count - read from field`, `change of state count - write to field`, `change of state time - present`, `change of state time - read from field`, `controller type - editable`, `controller type - present`, `controller type - read from field`, `controller type - write to field`, `critical`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `elapsed active time - editable`, `elapsed active time - present`, `elapsed active time - read from field`, `elapsed active time - write to field`, `event enable - present`, `event state - editable`, `event state - read from field`, `event state - write to field`, `event time stamps - present`, `inactive text`, `inactive text - editable`, `inactive text - present`, `inactive text - read from field`, `inactive text - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notify type - editable`, `notify type - present`, `notify type - read from field`, `notify type - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `polarity - editable`, `polarity - read from field`, `polarity - write to field`, `potential alarm source`, `present value - editable`, `present value - read from field`, `present value - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `reliability - present`, `reliability - read from field`, `return text`, `show property page text`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`, `template`, `time delay - editable`, `time delay - present`, `time delay - read from field`, `time delay - write to field`, `time of active time reset - present`, `time of active time reset - read from field`, `time of state count reset - present`, `time of state count reset - read from field`, `to-fault - editable`, `to-fault - read from field`, `to-fault - write to field`, `to-normal - editable`, `to-normal - read from field`, `to-normal - write to field`, `to-offnormal - editable`, `to-offnormal - read from field`, `to-offnormal - write to field`

#### BACnet Modeled Binary Output

- Type: `mbbo`
- Properties: `acked transitions - present`, `active text`, `active text - editable`, `active text - present`, `active text - read from field`, `active text - write to field`, `alarm text`, `category`, `change of state count - editable`, `change of state count - present`, `change of state count - read from field`, `change of state count - write to field`, `change of state time - present`, `change of state time - read from field`, `controller type - editable`, `controller type - present`, `controller type - read from field`, `controller type - write to field`, `critical`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `elapsed active time - editable`, `elapsed active time - present`, `elapsed active time - read from field`, `elapsed active time - write to field`, `event enable - present`, `event state - editable`, `event state - read from field`, `event state - write to field`, `event time stamps - present`, `feedback value - editable`, `feedback value - present`, `feedback value - read from field`, `feedback value - write to field`, `inactive text`, `inactive text - editable`, `inactive text - present`, `inactive text - read from field`, `inactive text - write to field`, `minimum off time - editable`, `minimum off time - present`, `minimum off time - read from field`, `minimum off time - write to field`, `minimum on time - editable`, `minimum on time - present`, `minimum on time - read from field`, `minimum on time - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notify type - editable`, `notify type - present`, `notify type - read from field`, `notify type - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `polarity - editable`, `polarity - read from field`, `polarity - write to field`, `potential alarm source`, `present value - editable`, `present value - read from field`, `present value - write to field`, `priority array - editable`, `priority array - read from field`, `priority array - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `reliability - present`, `reliability - read from field`, `relinquish default - editable`, `relinquish default - read from field`, `relinquish default - write to field`, `return text`, `show property page text`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`, `template`, `time delay - editable`, `time delay - present`, `time delay - read from field`, `time delay - write to field`, `time of active time reset - editable`, `time of active time reset - present`, `time of active time reset - read from field`, `time of active time reset - write to field`, `time of state count reset - present`, `time of state count reset - read from field`, `to-fault - editable`, `to-fault - read from field`, `to-fault - write to field`, `to-normal - editable`, `to-normal - read from field`, `to-normal - write to field`, `to-offnormal - editable`, `to-offnormal - read from field`, `to-offnormal - write to field`

#### BACnet Modeled Binary Value

- Type: `mbbv`
- Properties: `acked transitions - present`, `active text`, `active text - editable`, `active text - present`, `active text - read from field`, `active text - write to field`, `alarm text`, `alarm value - editable`, `alarm value - present`, `alarm value - read from field`, `alarm value - write to field`, `category`, `change of state count - editable`, `change of state count - present`, `change of state count - read from field`, `change of state count - write to field`, `change of state time - present`, `change of state time - read from field`, `critical`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `elapsed active time - editable`, `elapsed active time - present`, `elapsed active time - read from field`, `elapsed active time - write to field`, `event enable - present`, `event state - editable`, `event state - read from field`, `event state - write to field`, `inactive text`, `inactive text - editable`, `inactive text - present`, `inactive text - read from field`, `inactive text - write to field`, `minimum off time - editable`, `minimum off time - present`, `minimum off time - read from field`, `minimum off time - write to field`, `minimum on time - editable`, `minimum on time - present`, `minimum on time - read from field`, `minimum on time - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notify type - editable`, `notify type - present`, `notify type - read from field`, `notify type - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `potential alarm source`, `present value - editable`, `present value - read from field`, `present value - write to field`, `priority array - editable`, `priority array - present`, `priority array - read from field`, `priority array - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `reliability - editable`, `reliability - present`, `reliability - read from field`, `reliability - write to field`, `relinquish default - editable`, `relinquish default - present`, `relinquish default - read from field`, `relinquish default - write to field`, `return text`, `show property page text`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`, `template`, `time delay - editable`, `time delay - present`, `time delay - read from field`, `time delay - write to field`, `time of active time reset - present`, `time of active time reset - read from field`, `time of state count reset - present`, `time of state count reset - read from field`, `to-fault - editable`, `to-fault - read from field`, `to-fault - write to field`, `to-normal - editable`, `to-normal - read from field`, `to-normal - write to field`, `to-offnormal - editable`, `to-offnormal - read from field`, `to-offnormal - write to field`

#### BACnet Modeled Calendar

- Type: `mbcal`
- Properties: `date list - editable`, `date list - read from field`, `date list - write to field`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `present value - editable`, `present value - read from field`, `present value - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `show property page text`

#### BACnet Modeled Device

- Type: `mbdev`
- Properties: `active cov subscriptions - editable`, `active cov subscriptions - present`, `active cov subscriptions - read from field`, `active cov subscriptions - write to field`, `active vt sessions - editable`, `active vt sessions - present`, `active vt sessions - read from field`, `active vt sessions - write to field`, `apdu segment timeout - editable`, `apdu segment timeout - read from field`, `apdu segment timeout - write to field`, `apdu timeout - editable`, `apdu timeout - read from field`, `apdu timeout - write to field`, `application software version - editable`, `application software version - read from field`, `application software version - write to field`, `auto slave discovery - editable`, `auto slave discovery - present`, `auto slave discovery - read from field`, `auto slave discovery - write to field`, `backup failure timeout - editable`, `backup failure timeout - present`, `backup failure timeout - read from field`, `backup failure timeout - write to field`, `configuration files - editable`, `configuration files - present`, `configuration files - read from field`, `configuration files - write to field`, `controller address binding - editable`, `controller address binding - read from field`, `controller address binding - write to field`, `database revision - present`, `database revision - read from field`, `daylight savings status - editable`, `daylight savings status - present`, `daylight savings status - read from field`, `daylight savings status - write to field`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `firmware revision - editable`, `firmware revision - read from field`, `firmware revision - write to field`, `last restore time - editable`, `last restore time - present`, `last restore time - read from field`, `last restore time - write to field`, `list of session keys - editable`, `list of session keys - present`, `list of session keys - read from field`, `list of session keys - write to field`, `local date - editable`, `local date - present`, `local date - read from field`, `local date - write to field`, `local time - editable`, `local time - present`, `local time - read from field`, `local time - write to field`, `location - editable`, `location - present`, `location - read from field`, `location - write to field`, `manual slave address binding - editable`, `manual slave address binding - present`, `manual slave address binding - read from field`, `manual slave address binding - write to field`, `max apdu length accepted - editable`, `max apdu length accepted - read from field`, `max apdu length accepted - write to field`, `max info frames - editable`, `max info frames - present`, `max info frames - read from field`, `max info frames - write to field`, `max master - editable`, `max master - present`, `max master - read from field`, `max master - write to field`, `max segments accepted - editable`, `max segments accepted - present`, `max segments accepted - read from field`, `max segments accepted - write to field`, `model name - editable`, `model name - read from field`, `model name - write to field`, `number of apdu retries - editable`, `number of apdu retries - read from field`, `number of apdu retries - write to field`, `object instance`, `object list - editable`, `object list - read from field`, `object list - write to field`, `object name - editable`, `object name - read from field`, `object name - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `protocol conformance class - editable`, `protocol conformance class - read from field`, `protocol conformance class - write to field`, `protocol object types supported - editable`, `protocol object types supported - read from field`, `protocol object types supported - write to field`, `protocol services supported - editable`, `protocol services supported - read from field`, `protocol services supported - write to field`, `protocol version - editable`, `protocol version - read from field`, `protocol version - write to field`, `reference name`, `segmentation supported - editable`, `segmentation supported - read from field`, `segmentation supported - write to field`, `show property page text`, `slave address binding - editable`, `slave address binding - present`, `slave address binding - read from field`, `slave address binding - write to field`, `slave proxy enable - editable`, `slave proxy enable - present`, `slave proxy enable - read from field`, `slave proxy enable - write to field`, `system status - editable`, `system status - read from field`, `system status - write to field`, `time synchronization recipients - editable`, `time synchronization recipients - present`, `time synchronization recipients - read from field`, `time synchronization recipients - write to field`, `utc offset - editable`, `utc offset - present`, `utc offset - read from field`, `utc offset - write to field`, `vendor identifier - editable`, `vendor identifier - read from field`, `vendor identifier - write to field`, `vendor name - editable`, `vendor name - read from field`, `vendor name - write to field`, `vt classes supported - editable`, `vt classes supported - present`, `vt classes supported - read from field`, `vt classes supported - write to field`

#### BACnet Modeled Event Enrollment

- Type: `mbee`
- Properties: `acked transitions - present`, `alarm text`, `category`, `critical`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `event parameters - editable`, `event parameters - read from field`, `event parameters - write to field`, `event state - editable`, `event state - read from field`, `event state - write to field`, `event time stamps - present`, `event type - editable`, `event type - read from field`, `event type - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notify type - editable`, `notify type - read from field`, `notify type - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `object property reference - editable`, `object property reference - read from field`, `object property reference - write to field`, `potential alarm source`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `return text`, `show property page text`, `template`, `to-fault - editable`, `to-fault - read from field`, `to-fault - write to field`, `to-normal - editable`, `to-normal - read from field`, `to-normal - write to field`, `to-offnormal - editable`, `to-offnormal - read from field`, `to-offnormal - write to field`

#### BACnet Modeled file

- Type: `mbfil`
- Properties: `archive - editable`, `archive - read from field`, `archive - write to field`, `description`, `device alias`, `display name`, `editing privilege`, `file access method - editable`, `file access method - read from field`, `file access method - write to field`, `file size - editable`, `file size - read from field`, `file size - write to field`, `file type - editable`, `file type - read from field`, `file type - write to field`, `modification date - editable`, `modification date - read from field`, `modification date - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `read only - editable`, `read only - read from field`, `read only - write to field`, `record count - editable`, `record count - present`, `record count - read from field`, `record count - write to field`, `reference name`, `show property page text`

#### BACnet Modeled group

- Type: `mbgrp`
- Properties: `description`, `device alias`, `display name`, `editing privilege`, `list of group members - editable`, `list of group members - read from field`, `list of group members - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `present value - editable`, `present value - read from field`, `present value - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `show property page text`

#### BACnet Modeled loop

- Type: `mbloop`
- Properties: `acked transitions - editable`, `acked transitions - present`, `acked transitions - read from field`, `acked transitions - write to field`, `action - editable`, `action - read from field`, `action - write to field`, `bias - editable`, `bias - present`, `bias - read from field`, `bias - write to field`, `controlled variable reference - editable`, `controlled variable reference - read from field`, `controlled variable reference - write to field`, `controlled variable units - editable`, `controlled variable units - read from field`, `controlled variable units - write to field`, `controlled variable value - editable`, `controlled variable value - read from field`, `controlled variable value - write to field`, `cov increment - editable`, `cov increment - present`, `cov increment - read from field`, `cov increment - write to field`, `derivative constant - editable`, `derivative constant - present`, `derivative constant - read from field`, `derivative constant - write to field`, `derivative constant units - editable`, `derivative constant units - present`, `derivative constant units - read from field`, `derivative constant units - write to field`, `description`, `device alias`, `display name`, `editing privilege`, `error limit - editable`, `error limit - present`, `error limit - read from field`, `error limit - write to field`, `event enable - editable`, `event enable - present`, `event enable - read from field`, `event enable - write to field`, `event state - editable`, `event state - read from field`, `event state - write to field`, `event time stamps - editable`, `event time stamps - present`, `event time stamps - read from field`, `event time stamps - write to field`, `integral constant - editable`, `integral constant - present`, `integral constant - read from field`, `integral constant - write to field`, `integral constant units - editable`, `integral constant units - present`, `integral constant units - read from field`, `integral constant units - write to field`, `manipulated variable reference - editable`, `manipulated variable reference - read from field`, `manipulated variable reference - write to field`, `maximum output - editable`, `maximum output - present`, `maximum output - read from field`, `maximum output - write to field`, `minimum output - editable`, `minimum output - present`, `minimum output - read from field`, `minimum output - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notify type - editable`, `notify type - present`, `notify type - read from field`, `notify type - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `output units - editable`, `output units - read from field`, `output units - write to field`, `present value - editable`, `present value - read from field`, `present value - write to field`, `priority for writing - editable`, `priority for writing - read from field`, `priority for writing - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `proportional constant - editable`, `proportional constant - present`, `proportional constant - read from field`, `proportional constant - write to field`, `proportional constant units - editable`, `proportional constant units - present`, `proportional constant units - read from field`, `proportional constant units - write to field`, `reference name`, `reliability - editable`, `reliability - present`, `reliability - read from field`, `reliability - write to field`, `setpoint - editable`, `setpoint - read from field`, `setpoint - write to field`, `setpoint reference - editable`, `setpoint reference - read from field`, `setpoint reference - write to field`, `show property page text`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`, `time delay - editable`, `time delay - present`, `time delay - read from field`, `time delay - write to field`, `update interval - editable`, `update interval - present`, `update interval - read from field`, `update interval - write to field`

#### BACnet Modeled Multi-State Input

- Type: `mbmsi`
- Properties: `acked transitions - present`, `alarm text`, `alarm values - editable`, `alarm values - present`, `alarm values - read from field`, `alarm values - write to field`, `category`, `controller type - editable`, `controller type - present`, `controller type - read from field`, `controller type - write to field`, `critical`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `event enable - present`, `event state - editable`, `event state - read from field`, `event state - write to field`, `event time stamps - editable`, `event time stamps - present`, `event time stamps - read from field`, `event time stamps - write to field`, `fault values - editable`, `fault values - present`, `fault values - read from field`, `fault values - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notify type - editable`, `notify type - present`, `notify type - read from field`, `notify type - write to field`, `number of states - editable`, `number of states - read from field`, `number of states - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `potential alarm source`, `present value - editable`, `present value - read from field`, `present value - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `reliability - editable`, `reliability - present`, `reliability - read from field`, `reliability - write to field`, `return text`, `show property page text`, `state text`, `state text - editable`, `state text - present`, `state text - read from field`, `state text - write to field`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`, `template`, `time delay - editable`, `time delay - present`, `time delay - read from field`, `time delay - write to field`, `to-fault - editable`, `to-fault - read from field`, `to-fault - write to field`, `to-normal - editable`, `to-normal - read from field`, `to-normal - write to field`, `to-offnormal - editable`, `to-offnormal - read from field`, `to-offnormal - write to field`

#### BACnet Modeled Multi-State Output

- Type: `mbmso`
- Properties: `acked transitions - present`, `alarm text`, `category`, `controller type - editable`, `controller type - present`, `controller type - read from field`, `controller type - write to field`, `critical`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `event enable - present`, `event state - editable`, `event state - read from field`, `event state - write to field`, `event time stamps - editable`, `event time stamps - present`, `event time stamps - read from field`, `event time stamps - write to field`, `feedback value - editable`, `feedback value - present`, `feedback value - read from field`, `feedback value - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notify type - editable`, `notify type - present`, `notify type - read from field`, `notify type - write to field`, `number of states - editable`, `number of states - read from field`, `number of states - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `potential alarm source`, `present value - editable`, `present value - read from field`, `present value - write to field`, `priority array - read from field`, `priority array - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `reliability - editable`, `reliability - present`, `reliability - read from field`, `reliability - write to field`, `relinquish default - editable`, `relinquish default - read from field`, `relinquish default - write to field`, `return text`, `show property page text`, `state text`, `state text - editable`, `state text - present`, `state text - read from field`, `state text - write to field`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`, `template`, `time delay - editable`, `time delay - present`, `time delay - read from field`, `time delay - write to field`, `to-fault - editable`, `to-fault - read from field`, `to-fault - write to field`, `to-normal - editable`, `to-normal - read from field`, `to-normal - write to field`, `to-offnormal - editable`, `to-offnormal - read from field`, `to-offnormal - write to field`

#### BACnet Modeled Multi-State Value

- Type: `mbmsv`
- Properties: `acked transitions - editable`, `acked transitions - present`, `acked transitions - read from field`, `acked transitions - write to field`, `alarm text`, `alarm values - editable`, `alarm values - present`, `alarm values - read from field`, `alarm values - write to field`, `category`, `critical`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `event enable - present`, `event state - editable`, `event state - read from field`, `event state - write to field`, `event time stamps - editable`, `event time stamps - present`, `event time stamps - read from field`, `event time stamps - write to field`, `fault values - editable`, `fault values - present`, `fault values - read from field`, `fault values - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notify type - editable`, `notify type - present`, `notify type - read from field`, `notify type - write to field`, `number of states - editable`, `number of states - read from field`, `number of states - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `potential alarm source`, `present value - editable`, `present value - read from field`, `present value - write to field`, `priority array - present`, `priority array - read from field`, `priority array - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `reliability - editable`, `reliability - present`, `reliability - read from field`, `reliability - write to field`, `relinquish default - editable`, `relinquish default - present`, `relinquish default - read from field`, `relinquish default - write to field`, `return text`, `show property page text`, `state text`, `state text - editable`, `state text - present`, `state text - read from field`, `state text - write to field`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`, `template`, `time delay - editable`, `time delay - present`, `time delay - read from field`, `time delay - write to field`, `to-fault - editable`, `to-fault - read from field`, `to-fault - write to field`, `to-normal - editable`, `to-normal - read from field`, `to-normal - write to field`, `to-offnormal - editable`, `to-offnormal - read from field`, `to-offnormal - write to field`

#### BACnet Modeled Notification Class

- Type: `mbnc`
- Properties: `ack required - editable`, `ack required - read from field`, `ack required - write to field`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `notification class - editable`, `notification class - read from field`, `notification class - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `priority - editable`, `priority - read from field`, `priority - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `recipient list - editable`, `recipient list - read from field`, `recipient list - write to field`, `reference name`, `show property page text`

#### BACnet Modeled Program

- Type: `mbprg`
- Properties: `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `description of halt - editable`, `description of halt - present`, `description of halt - read from field`, `description of halt - write to field`, `device alias`, `display name`, `editing privilege`, `instance of - editable`, `instance of - present`, `instance of - read from field`, `instance of - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `program change - editable`, `program change - read from field`, `program change - write to field`, `program location - editable`, `program location - present`, `program location - read from field`, `program location - write to field`, `program state - editable`, `program state - read from field`, `program state - write to field`, `reason for halt - editable`, `reason for halt - present`, `reason for halt - read from field`, `reason for halt - write to field`, `reference name`, `reliability - editable`, `reliability - present`, `reliability - read from field`, `reliability - write to field`, `show property page text`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`

#### BACnet Modeled Pulse Converter

- Type: `mbpc`
- Properties: `acked transitions - editable`, `acked transitions - present`, `acked transitions - read from field`, `acked transitions - write to field`, `adjust value - editable`, `adjust value - read from field`, `adjust value - write to field`, `count - editable`, `count - read from field`, `count - write to field`, `count before change - editable`, `count before change - read from field`, `count before change - write to field`, `count change time - editable`, `count change time - read from field`, `count change time - write to field`, `cov increment - editable`, `cov increment - present`, `cov increment - read from field`, `cov increment - write to field`, `cov period - editable`, `cov period - present`, `cov period - read from field`, `cov period - write to field`, `deadband - editable`, `deadband - present`, `deadband - read from field`, `deadband - write to field`, `description`, `device alias`, `display name`, `editing privilege`, `event enable - editable`, `event enable - present`, `event enable - read from field`, `event enable - write to field`, `event state - editable`, `event state - read from field`, `event state - write to field`, `event time stamps - editable`, `event time stamps - present`, `event time stamps - read from field`, `event time stamps - write to field`, `high limit - editable`, `high limit - present`, `high limit - read from field`, `high limit - write to field`, `input reference - editable`, `input reference - present`, `input reference - read from field`, `input reference - write to field`, `limit enable - editable`, `limit enable - present`, `limit enable - read from field`, `limit enable - write to field`, `low limit - editable`, `low limit - present`, `low limit - read from field`, `low limit - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notify type - editable`, `notify type - present`, `notify type - read from field`, `notify type - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `present value - editable`, `present value - read from field`, `present value - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `reliability - editable`, `reliability - present`, `reliability - read from field`, `reliability - write to field`, `scale factor - editable`, `scale factor - read from field`, `scale factor - write to field`, `show property page text`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`, `time delay - editable`, `time delay - present`, `time delay - read from field`, `time delay - write to field`, `units - editable`, `units - read from field`, `units - write to field`, `update time - editable`, `update time - read from field`, `update time - write to field`

#### BACnet Modeled Schedule

- Type: `mbsched`
- Properties: `array resize write index`, `array resize write past end`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `effective period - editable`, `effective period - read from field`, `effective period - write to field`, `exception schedule - editable`, `exception schedule - present`, `exception schedule - read from field`, `exception schedule - write to field`, `list of object property references - editable`, `list of object property references - read from field`, `list of object property references - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `out of service - editable`, `out of service - read from field`, `out of service - write to field`, `present value - editable`, `present value - read from field`, `present value - write to field`, `priority for writing - editable`, `priority for writing - read from field`, `priority for writing - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `reference name`, `reliability - read from field`, `schedule category`, `schedule default - editable`, `schedule default - present`, `schedule default - read from field`, `schedule default - write to field`, `show property page text`, `status flags - editable`, `status flags - read from field`, `status flags - write to field`, `supports dated weekly schedules`, `type`, `weekly schedule - editable`, `weekly schedule - present`, `weekly schedule - read from field`, `weekly schedule - write to field`

#### BACnet Modeled Trend

- Type: `mbtrend`
- Properties: `acked transitions - editable`, `acked transitions - present`, `acked transitions - read from field`, `acked transitions - write to field`, `buffer size - editable`, `buffer size - read from field`, `buffer size - write to field`, `client cov increment - editable`, `client cov increment - present`, `client cov increment - read from field`, `client cov increment - write to field`, `cov resubscription interval - editable`, `cov resubscription interval - present`, `cov resubscription interval - read from field`, `cov resubscription interval - write to field`, `current notify time - editable`, `current notify time - present`, `current notify time - read from field`, `current notify time - write to field`, `description`, `description - editable`, `description - present`, `description - read from field`, `description - write to field`, `device alias`, `display name`, `editing privilege`, `event enable - present`, `event state - editable`, `event state - read from field`, `event state - write to field`, `event time stamps - editable`, `event time stamps - present`, `event time stamps - read from field`, `event time stamps - write to field`, `last notify record - editable`, `last notify record - present`, `last notify record - read from field`, `last notify record - write to field`, `log buffer - editable`, `log buffer - read from field`, `log buffer - write to field`, `log deviceobjectproperty - editable`, `log deviceobjectproperty - present`, `log deviceobjectproperty - read from field`, `log deviceobjectproperty - write to field`, `log enable - editable`, `log enable - read from field`, `log enable - write to field`, `log interval - editable`, `log interval - present`, `log interval - read from field`, `log interval - write to field`, `notification class - editable`, `notification class - present`, `notification class - read from field`, `notification class - write to field`, `notification threshold - editable`, `notification threshold - present`, `notification threshold - read from field`, `notification threshold - write to field`, `notify type - editable`, `notify type - present`, `notify type - read from field`, `notify type - write to field`, `object instance`, `object name - editable`, `object name - read from field`, `object name - write to field`, `previous notify time - editable`, `previous notify time - present`, `previous notify time - read from field`, `previous notify time - write to field`, `profile name - editable`, `profile name - present`, `profile name - read from field`, `profile name - write to field`, `record count - editable`, `record count - read from field`, `record count - write to field`, `records since notification - editable`, `records since notification - present`, `records since notification - read from field`, `records since notification - write to field`, `reference name`, `show property page text`, `start time - editable`, `start time - present`, `start time - read from field`, `start time - write to field`, `stop time - editable`, `stop time - present`, `stop time - read from field`, `stop time - write to field`, `stop when full - editable`, `stop when full - read from field`, `stop when full - write to field`, `to-fault - editable`, `to-fault - read from field`, `to-fault - write to field`, `to-normal - editable`, `to-normal - read from field`, `to-normal - write to field`, `to-offnormal - editable`, `to-offnormal - read from field`, `to-offnormal - write to field`, `total record count - editable`, `total record count - read from field`, `total record count - write to field`, `trend conformance level`

#### BACnet Multi-State Value Parameter

- Type: `bmsvp`
- Properties: `alarm enabled`, `alarm requires acknowledge`, `alarm text`, `category`, `critical`, `default value`, `delay seconds`, `description`, `display name`, `editing privilege`, `fault enabled`, `network visible`, `object id is preset`, `object id number`, `potential alarm source`, `property page text`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `show property page text`, `state text`, `template`

#### BACnet Multi-State Value Parameter - 20 States

- Type: `bmsvpx2`
- Properties: `alarm enabled`, `alarm requires acknowledge`, `alarm text`, `category`, `critical`, `default value`, `delay seconds`, `description`, `display name`, `editing privilege`, `fault enabled`, `network visible`, `object id is preset`, `object id number`, `potential alarm source`, `property page text`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `show property page text`, `state text`, `template`

#### BACnet Multi-State Value Status

- Type: `bmsvs`
- Properties: `alarm enable`, `alarm requires acknowledge`, `alarm text`, `category`, `critical`, `delay seconds`, `description`, `display name`, `editing privilege`, `fault enabled`, `network visible`, `object id is preset`, `object id number`, `potential alarm source`, `property page text`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `show property page text`, `state text`, `template`

#### BACnet Multi-State Value Status - 20 States

- Type: `bmsvsx2`
- Properties: `alarm enable`, `alarm requires acknowledge`, `alarm text`, `category`, `critical`, `delay seconds`, `description`, `display name`, `editing privilege`, `fault enabled`, `network visible`, `object id is preset`, `object id number`, `potential alarm source`, `property page text`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `show property page text`, `state text`, `template`

#### BACnet Pressure Dependent Control

- Type: `bpd`
- Properties: `cool max object id is preset`, `cool max object id number`, `cool max pos description`, `cool max pos network visible`, `cool max pos reference name`, `cool min object id is preset`, `cool min object id number`, `cool min pos description`, `cool min pos network visible`, `cool min pos reference name`, `cooling max`, `cooling min`, `damper motor travel time`, `direction`, `display name`, `editing privilege`, `flow measurement units`, `flow tab description`, `flow tab object id is preset`, `flow tab object id number`, `heat max object id is preset`, `heat max object id number`, `heat max pos description`, `heat max pos network visible`, `heat max pos reference name`, `heat min object id number`, `heat min pos description`, `heat min pos network visible`, `heat min pos reference name`, `heating max`, `heating min`, `heating min object id is preset`, `property page text`, `reference name`, `reheat min`, `reheat min object id is preset`, `reheat min object id number`, `reheat min pos description`, `reheat min pos network visible`, `reheat min pos reference name`, `show property page text`, `vent pos description`, `vent pos network visible`, `vent pos object id is preset`, `vent pos object id number`, `vent pos reference name`, `vent position`

#### BACnet Provider

- Type: `provider`
- Properties: `application instance`, `application type`, `collector address`, `feedback expiration time`, `name`, `network number`, `output update time`, `reference name`, `show property page text`

#### BACnet Time Clock

- Type: `bclock`
- Properties: `active text`, `alarm enable`, `alarm requires acknowledge`, `alarm text`, `category`, `critical`, `delay seconds`, `description`, `display name`, `editing privilege`, `fault enabled`, `inactive text`, `minimum off time`, `minimum on time`, `network visible`, `object id is preset`, `object id number`, `occupied`, `potential alarm source`, `property page text`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `schedule category`, `scheduled duration`, `show property page text`, `template`, `unscheduled value`

#### BACnet Time Clock with TLO

- Type: `btloclock`
- Properties: `active text`, `alarm enable`, `alarm requires acknowledge`, `alarm text`, `category`, `critical`, `delay seconds`, `description`, `display name`, `editing privilege`, `fault enabled`, `inactive text`, `minimum off time`, `minimum on time`, `network visible`, `object id is preset`, `object id number`, `occupied`, `potential alarm source`, `property page text`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `schedule category`, `scheduled duration`, `show property page text`, `template`, `unscheduled value`

#### BACnet Zone Setpoint With Learning Adaptive Optimal Start

- Type: `bspt`
- Properties: `air source linkage`, `capacity limit`, `color change hysteresis`, `cool setpoint adjust cov increment`, `cool setpoint adjust description`, `cool setpoint adjust network visible`, `cool setpoint adjust object name`, `cooling adjustment object id is preset`, `cooling adjustment object id number`, `cooling alarm respond`, `cooling capacity`, `cooling demand 1 width`, `cooling demand 2 width`, `cooling demand 3 width`, `cooling design temperature`, `cooling trim`, `dark blue respond`, `dark blue width`, `demand limiting`, `editing privilege`, `effective cool setpoint allocate memory for`, `effective cool setpoint cov increment`, `effective cool setpoint enable`, `effective cool setpoint enable trend historian`, `effective cool setpoint interval`, `effective cool setpoint keep historical trends for`, `effective cool setpoint network visible`, `effective cooling description`, `effective cooling object id is preset`, `effective cooling object id number`, `effective cooling object name`, `effective cooling trend log description`, `effective cooling trend log object name`, `effective heat setpoint allocate memory for`, `effective heat setpoint cov increment`, `effective heat setpoint enable`, `effective heat setpoint enable trend historian`, `effective heat setpoint interval`, `effective heat setpoint keep historical trends for`, `effective heat setpoint network visible`, `effective heating description`, `effective heating object id is preset`, `effective heating object id number`, `effective heating object name`, `effective heating trend log description`, `effective heating trend log object name`, `free cooling width`, `heat setpoint adjust cov increment`, `heat setpoint adjust description`, `heat setpoint adjust network visible`, `heat setpoint adjust object name`, `heating adjustment object id is preset`, `heating adjustment object id number`, `heating alarm respond`, `heating capacity`, `heating demand 1 width`, `heating demand 2 width`, `heating demand 3 width`, `heating design temperature`, `heating trim`, `learning adaptive`, `light blue respond`, `light blue width`, `minimum setpoint separation`, `name`, `occ status trend log allocate memory for`, `occ status trend log description`, `occ status trend log enable`, `occ status trend log enable trend historian`, `occ status trend log interval`, `occ status trend log keep historical trends for`, `occ status trend log object name`, `occupied cool setpoint description`, `occupied cool setpoint network visible`, `occupied cool setpoint object name`, `occupied cooling`, `occupied cooling object id is preset`, `occupied cooling object id number`, `occupied heat setpoint description`, `occupied heat setpoint network visible`, `occupied heat setpoint object name`, `occupied heating`, `occupied heating object id is preset`, `occupied heating object id number`, `occupied status trend log network visible`, `optimal start`, `orange respond`, `orange width`, `property page text`, `reference name`, `setpoint adjust`, `show property page text`, `units`, `unoccupied cool setpoint description`, `unoccupied cool setpoint network visible`, `unoccupied cool setpoint object name`, `unoccupied cooling`, `unoccupied cooling object id is preset`, `unoccupied cooling object id number`, `unoccupied heat setpoint description`, `unoccupied heat setpoint network visible`, `unoccupied heat setpoint object name`, `unoccupied heating`, `unoccupied heating object id is preset`, `unoccupied heating object id number`, `use orphan trend network visible`, `yellow respond`, `yellow width`, `zone linkage`, `zone temp trend log allocate memory for`, `zone temp trend log description`, `zone temp trend log enable`, `zone temp trend log enable trend historian`, `zone temp trend log interval`, `zone temp trend log keep historical trends for`, `zone temp trend log object name`, `zone temperature trend log network visible`

#### BACnetPID

- Type: `bpid`
- Properties: `action`, `allocate memory for`, `bacnet writable`, `bias`, `calculate continually`, `dead band`, `derivative`, `description`, `editing privilege`, `enable trend historian`, `enable trend log`, `has bias input`, `has derivative input`, `has integral input`, `has interval input`, `has pause input`, `has proportional input`, `has ramp time input`, `input`, `input cov increment`, `integral`, `keep historical trends for`, `loop`, `loop object id is preset`, `min ramp time to transition between 0 and 100%`, `name`, `network visible`, `pid out`, `pid out cov increment`, `property page text`, `proportional`, `reference name`, `sample every`, `setpoint`, `setpoint and input units`, `setpoint cov increment`, `show property page text`, `update interval`

#### Binary Constant

- Type: `constb`
- Properties: `active text`, `inactive text`, `present value`, `reference name`, `type`

#### Binary Network Input

- Type: `gbi`
- Properties: `active text`, `address`, `communications enabled`, `default value`, `display name`, `editable address`, `editing privilege`, `inactive text`, `reference name`, `refresh time`, `show property page text`, `simulation value`

#### Binary Network Input 2

- Type: `gbi2`
- Properties: `active text`, `address`, `communications enabled`, `default value`, `display name`, `editable address`, `editable secondary address`, `editing privilege`, `inactive text`, `reference name`, `refresh time`, `secondary address`, `show property page text`, `simulation value`, `valid`

#### Binary Network Output

- Type: `bno`
- Properties: `active text`, `address`, `communications enabled`, `display name`, `editable address`, `editing privilege`, `inactive text`, `reference name`, `refresh time`, `show property page text`

#### Binary Network Output 2

- Type: `bno2`
- Properties: `active text`, `address`, `communications enabled`, `display name`, `editable address`, `editing privilege`, `inactive text`, `reference name`, `refresh time`, `show property page text`

#### Binary Parameter

- Type: `parb`
- Properties: `active text`, `default value`, `editing privilege`, `inactive text`, `momentary`, `property page text`, `reference name`, `show property page text`, `type`

#### Binary Sensed Value Input

- Type: `bsvi`
- Properties: `1 - enable`, `2 - enable`, `3 - enable`, `4 - enable`, `5 - enable`, `active text`, `alarm display`, `alarm enabled`, `alarm requires acknowledge`, `alarm state`, `alarm text`, `allocate memory for`, `category`, `combination algorithm`, `cov enable`, `critical`, `delay seconds`, `description`, `diagnostics display`, `display active text`, `display inactive text`, `display name`, `display order`, `display source`, `editing privilege`, `enable trend historian`, `enable trend log`, `fault enabled`, `home display`, `inactive text`, `information display`, `keep historical trends for`, `maintenance display`, `network visible`, `potential alarm source`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `show property page text`, `simulation value`, `tagged type`, `template`, `use defaults`, `user defined screen`, `valid`

#### Binary Status

- Type: `statb`
- Properties: `active text`, `inactive text`, `property page text`, `reference name`, `show property page text`, `type`

### C

#### Change Sign

- Type: `chs`
- Properties: `reference name`

#### Constant Duty Cycle

- Type: `dutyp`
- Properties: `duty cycle`, `editing privilege`, `full cycle every`, `property page text`, `reference name`, `show property page text`

#### Constant High Limit

- Type: `hilimp`
- Properties: `editing privilege`, `high limit`, `property page text`, `reference name`, `show property page text`

#### Constant High Signal Selector

- Type: `hiselp`
- Properties: `constant`, `editing privilege`, `property page text`, `reference name`, `show property page text`

#### Constant Low Limit

- Type: `lolimp`
- Properties: `editing privilege`, `low limit`, `property page text`, `reference name`, `show property page text`

#### Constant Low Signal Selector

- Type: `loselp`
- Properties: `constant`, `editing privilege`, `property page text`, `reference name`, `show property page text`

#### Cosine

- Type: `cos`
- Properties: `reference name`

### D

#### Delay On Break

- Type: `delbrk`
- Properties: `delay`, `editing privilege`, `property page text`, `reference name`, `show property page text`

#### Delay On Make

- Type: `delmak`
- Properties: `delay`, `editing privilege`, `property page text`, `reference name`, `show property page text`

#### Device Alias

- Type: `mbdevalias`
- Properties: `device alias`, `device instance`, `reference name`

#### Dewpoint Temperature Calculator

- Type: `dewp`
- Properties: `reference name`

#### Digital to Analog Converter

- Type: `dta`
- Properties: `reference name`

#### Digital Trend

- Type: `bdt`
- Properties: `active text`, `allocate memory for`, `description`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `inactive text`, `keep historical trends for`, `reference name`, `sample every`

#### Digital Trend with Sample Trigger

- Type: `bdt2`
- Properties: `active text`, `allocate memory for`, `description`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `inactive text`, `keep historical trends for`, `reference name`

#### Digital Wire Lock

- Type: `wireld`
- Properties: `begin date`, `begin time`, `dated`, `display name`, `editing privilege`, `enable`, `end date`, `end time`, `locked value`, `property page text`, `reference name`, `show property page text`

#### Divide

- Type: `div`
- Properties: `reference name`

#### Divide Variable by Constant

- Type: `divp`
- Properties: `constant`, `editing privilege`, `property page text`, `reference name`, `show property page text`

#### DO/DI Proof

- Type: `proof`
- Properties: `debounce time`, `editing privilege`, `feedback delay`, `property page text`, `reference name`, `show property page text`

### E

#### Enthalpy Calculator

- Type: `enth`
- Properties: `reference name`

#### Exclusive Or

- Type: `xor`
- Properties: `reference name`

#### Exponent

- Type: `exp`
- Properties: `reference name`

### F

#### Floating Motor

- Type: `bfm`
- Properties: `alarm requires acknowledge`, `alarm text`, `allocate memory for`, `category`, `close expander`, `close output number`, `close output type`, `cov increment`, `critical`, `dead band`, `delay seconds`, `description`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `fault enabled`, `full travel time is`, `high limit`, `high limit enable`, `keep historical trends for`, `low limit`, `low limit enable`, `maintain contact closure if output equals 0 or 100%`, `maximum value`, `min pulse width`, `minimum value`, `network visible`, `object id is preset`, `object id number`, `open expander`, `open output number`, `open output type`, `potential alarm source`, `reference name`, `resolution`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `show property page text`, `template`, `units`

### G

#### Get System Status

- Type: `syssta`
- Properties: `property page text`, `reference name`, `show property page text`, `type`

#### Get System Variable

- Type: `sysvar`
- Properties: `property page text`, `reference name`, `show property page text`, `type`

### H

#### High Peak Recorder

- Type: `peak2`
- Properties: `property page text`, `reference name`, `show property page text`

#### History Recorder

- Type: `hist2`
- Properties: `editing privilege`, `property page text`, `reference name`, `show property page text`

### I

#### Integrator

- Type: `integ`
- Properties: `display resolution`, `editing privilege`, `property page text`, `rate`, `reference name`, `show property page text`

### L

#### Latch

- Type: `ffsr`
- Properties: `editing privilege`, `property page text`, `reference name`, `show property page text`

#### Lead/Standby

- Type: `ldstby`
- Properties: `begin at`, `editing privilege`, `preset runtime value`, `property page text`, `reference name`, `show property page text`, `swap based on runtime`, `swap lead output after`

#### Linear Converter

- Type: `ratio`
- Properties: `editing privilege`, `input from`, `input to`, `output from`, `output to`, `property page text`, `reference name`, `show property page text`

#### Linear Converter for Variable Inputs

- Type: `ratiov`
- Properties: `reference name`

#### Log

- Type: `log`
- Properties: `reference name`

#### LogiStat Zone Sensor

- Type: `lstat`
- Properties: `alarm requires acknowledge`, `alarm text`, `allocate memory for`, `cancel override if input closed for greater than`, `category`, `cov increment`, `critical`, `dead band`, `delay seconds`, `description`, `display name`, `each pulse`, `editing privilege`, `enable trend historian`, `enable trend log`, `fault enabled`, `high limit`, `high limit enable`, `keep historical trends for`, `low limit`, `low limit enable`, `max accum`, `network visible`, `object id is preset`, `object id number`, `potential alarm source`, `reference name`, `resolution`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `setpoint adjust`, `template`, `tlo override`, `zone temp`, `zone temp units`

#### Low Peak Recorder

- Type: `valy2`
- Properties: `property page text`, `reference name`, `show property page text`

### M

#### Maximum "On" Timer

- Type: `maxon`
- Properties: `duration`, `editing privilege`, `property page text`, `reference name`, `show property page text`

#### Maximum Analog

- Type: `pollmax`
- Properties: `communications enabled`, `default value`, `display name`, `display resolution`, `editing privilege`, `property page text`, `reference name`, `refresh time`, `show property page text`, `simulation value`, `valid`

#### Minimum Analog

- Type: `pollmin`
- Properties: `communications enabled`, `default value`, `display name`, `display resolution`, `editing privilege`, `property page text`, `reference name`, `refresh time`, `show property page text`, `simulation value`, `valid`

#### Minimum On/Off Timer

- Type: `moo`
- Properties: `editing privilege`, `minimum off time`, `minimum on time`, `property page text`, `reference name`, `show property page text`

#### Modulo Divide by Constant

- Type: `modp`
- Properties: `constant`, `editing privilege`, `property page text`, `reference name`, `show property page text`

#### Modulus

- Type: `mod`
- Properties: `reference name`

#### Multi-state BACnet Time Clock

- Type: `bmsclock`
- Properties: `alarm enable`, `alarm requires acknowledge`, `alarm text`, `category`, `critical`, `delay seconds`, `description`, `display name`, `editing privilege`, `fault enabled`, `network visible`, `object id is preset`, `object id number`, `potential alarm source`, `property page text`, `reference name`, `return enabled`, `return requires acknowledge`, `return text`, `schedule category`, `scheduled duration`, `scheduler`, `show property page text`, `state text`, `template`, `unscheduled value`

#### Multiply

- Type: `mul`
- Properties: `reference name`

#### Multiply Constant Times Variable

- Type: `mulp`
- Properties: `constant`, `editing privilege`, `property page text`, `reference name`, `show property page text`

### N

#### Natural Log

- Type: `ln`
- Properties: `reference name`

#### Not

- Type: `not`
- Properties: `reference name`

### O

#### OCL

- Type: `ocl`
- Properties: `data 1`, `data 10`, `data 11`, `data 12`, `data 13`, `data 14`, `data 15`, `data 16`, `data 17`, `data 18`, `data 19`, `data 2`, `data 20`, `data 21`, `data 22`, `data 23`, `data 24`, `data 3`, `data 4`, `data 5`, `data 6`, `data 7`, `data 8`, `data 9`, `editing privilege`, `feedback data 1`, `feedback data 2`, `feedback data 3`, `feedback data 4`, `feedback data 5`, `feedback data 6`, `feedback data 7`, `feedback data 8`, `feedback value 1`, `feedback value 2`, `feedback value 3`, `feedback value 4`, `feedback value 5`, `feedback value 6`, `feedback value 7`, `feedback value 8`, `number of providers`, `ocl text`, `provider index`, `reference name`, `show property page text`, `type 1`, `type 10`, `type 11`, `type 12`, `type 13`, `type 14`, `type 15`, `type 16`, `type 17`, `type 18`, `type 19`, `type 2`, `type 20`, `type 21`, `type 22`, `type 23`, `type 24`, `type 3`, `type 4`, `type 5`, `type 6`, `type 7`, `type 8`, `type 9`

#### Or

- Type: `or`
- Properties: `reference name`

#### Or

- Type: `or3`
- Properties: `reference name`

#### Or

- Type: `or4`
- Properties: `reference name`

#### Or

- Type: `or5`
- Properties: `reference name`

### P

#### PID-Direct Acting

- Type: `pid2da`
- Properties: `bias`, `derivative`, `editing privilege`, `hold i error`, `integral`, `interval`, `property page text`, `proportional`, `reference name`, `show property page text`

#### PID-Reverse Acting

- Type: `pid2ra`
- Properties: `bias`, `derivative`, `editing privilege`, `hold i error`, `integral`, `interval`, `property page text`, `proportional`, `reference name`, `show property page text`

#### Prime Variable

- Type: `prime`
- Properties: `reference name`

#### Pulse to Analog Input

- Type: `bpta`
- Properties: `alarm requires acknowledge`, `alarm text`, `allocate memory for`, `category`, `cov increment`, `critical`, `dead band`, `delay seconds`, `description`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `expander`, `fault enabled`, `gain`, `high limit`, `high limit enable`, `input number`, `input type`, `keep historical trends for`, `low limit`, `low limit enable`, `max pres value`, `minimum pres value`, `network visible`, `object id is preset`, `object id number`, `potential alarm source`, `pulse window`, `reference name`, `resolution`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `show property page text`, `simulation value`, `template`, `units`

#### Pulse-Width Output

- Type: `bpwm`
- Properties: `additional %`, `alarm requires acknowledge`, `alarm text`, `allocate memory for`, `category`, `cov increment`, `critical`, `dead band`, `delay seconds`, `description`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `expander`, `fault enabled`, `high limit`, `high limit enable`, `keep historical trends for`, `low limit`, `low limit enable`, `maximum`, `maximum value`, `minimum`, `minimum 0%`, `minimum value`, `network visible`, `object id is preset`, `object id number`, `output number`, `output type`, `potential alarm source`, `reference name`, `resolution`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `show property page text`, `template`, `units`

### R

#### Ramp Up/Down Control

- Type: `slew`
- Properties: `decrease`, `decrease interval`, `display resolution`, `editing privilege`, `increase`, `increase interval`, `property page text`, `reference name`, `show property page text`

#### Round Up/Down

- Type: `rnd`
- Properties: `reference name`

#### RS Zone Sensor

- Type: `rs`
- Properties: `alarm input`, `alarm requires acknowledge`, `alarm text`, `allocate memory for`, `category`, `cov increment`, `critical`, `dead band`, `delay seconds`, `display name`, `each pulse`, `editing privilege`, `enable trend historian`, `enable trend log`, `fault enabled`, `high limit`, `high limit enable`, `keep historical trends for`, `low limit`, `low limit enable`, `maximum accumulation`, `oat input`, `override object id is preset`, `override object id number`, `override time remaining description`, `override time remaining network visible`, `potential alarm source`, `reference name`, `reset setpoint adjust to zero when unoccupied`, `resolution`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `sensor calculation method`, `setpoint adjustment value`, `show property page text`, `template`, `tlo display name`, `tlo override`, `units`, `zone object id is preset`, `zone object id number`, `zone temp description`, `zone temp network visible`, `zone temp units`, `zone temp value`

#### RS Zone Sensor with Fan Control

- Type: `rsf`
- Properties: `alarm input`, `alarm requires acknowledge`, `alarm text`, `allocate memory for`, `aux analog input 1`, `aux analog input 1 units`, `aux analog input 2`, `aux analog input 2 units`, `aux binary input 1`, `aux binary input 2`, `category`, `cov increment`, `critical`, `dead band`, `delay seconds`, `disable idle display`, `disable info button`, `display name`, `editing privilege`, `enable trend historian`, `enable trend log`, `fan speed`, `fault enabled`, `high limit`, `high limit enable`, `keep historical trends for`, `low limit`, `low limit enable`, `maintain continuous through power fail`, `maintain mode through power failure`, `maximum accumulation`, `mode`, `mode 1 heat/cool`, `mode 1 large text`, `mode 1 occupied/unoccupied`, `mode 2 heat/cool`, `mode 2 large text`, `mode 2 occupied/unoccupied`, `mode 3 heat/cool`, `mode 3 large text`, `mode 3 occupied/unoccupied`, `mode 4 heat/cool`, `mode 4 large text`, `mode 4 occupied/unoccupied`, `mode reset`, `modes available`, `number of speeds`, `oat input`, `only allow auto on unoccupied`, `order of speeds`, `override object id is preset`, `override object id number`, `override time remaining description`, `override time remaining network visible`, `potential alarm source`, `reference name`, `reset mode to`, `reset setpoint adjust to zero when unoccupied`, `resolution`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `sensor calculation method`, `setpoint adjustment value`, `show property page text`, `template`, `tlo display name`, `tlo operating sequence`, `tlo override`, `units`, `zone object id is preset`, `zone object id number`, `zone temp description`, `zone temp network visible`, `zone temp units`, `zone temp value`

#### Runtime Accumulation

- Type: `rt`
- Properties: `begin at`, `editing privilege`, `preset runtime value`, `property page text`, `reference name`, `show property page text`

#### Runtime Monitor

- Type: `setrt`
- Properties: `editing privilege`, `limit`, `property page text`, `reference name`, `show property page text`

### S

#### Sensor Binder

- Type: `snb`
- Properties: `1 - address`, `1 - area`, `1 - lock display`, `1 - network type`, `2 - address`, `2 - area`, `2 - lock display`, `2 - network type`, `3 - address`, `3 - area`, `3 - lock display`, `3 - network type`, `4 - address`, `4 - area`, `4 - lock display`, `4 - network type`, `5 - address`, `5 - area`, `5 - lock display`, `5 - network type`, `editing privilege`, `reference name`, `show property page text`, `simulation value`

#### Set Color

- Type: `setclr`
- Properties: `property page text`, `reference name`, `show property page text`

#### Set Color if True

- Type: `setcl`
- Properties: `color`, `editing privilege`, `reference name`

#### Setpoint Optimization

- Type: `opt`
- Properties: `and respond by`, `but do not respond by more than`, `editing privilege`, `every`, `initial`, `maximum`, `minimum`, `property page text`, `reference name`, `show property page text`, `trim by`

#### Sine

- Type: `sin`
- Properties: `reference name`

#### Square Root

- Type: `sqrt`
- Properties: `reference name`

#### Subtract

- Type: `sub`
- Properties: `reference name`

#### Subtract Constant from Variable

- Type: `subp`
- Properties: `constant`, `editing privilege`, `property page text`, `reference name`, `show property page text`

#### Sunrise Sunset

- Type: `srss2`
- Properties: `daylight saving`, `editing privilege`, `latitude degrees`, `latitude minutes`, `longitude degrees`, `longitude minutes`, `property page text`, `reference name`, `show property page text`, `sunrise`, `sunset`

#### Switch

- Type: `sw`
- Properties: `reference name`

#### Switch-NC to Constant

- Type: `swpno`
- Properties: `constant`, `editing privilege`, `property page text`, `reference name`, `show property page text`

#### Switch-NC to Variable

- Type: `swpnc`
- Properties: `constant`, `editing privilege`, `property page text`, `reference name`, `show property page text`

### T

#### Tangent

- Type: `tan`
- Properties: `reference name`

#### Text

- Type: `text`
- Properties: `property page text`, `reference name`, `show property page text`, `type`

#### Time Constant

- Type: `constt`
- Properties: `present value`, `reference name`

#### Time Parameter

- Type: `part`
- Properties: `default value`, `editing privilege`, `property page text`, `reference name`, `show property page text`

#### Time Status

- Type: `statt`
- Properties: `property page text`, `reference name`, `show property page text`

#### Timed Local Override

- Type: `btlo`
- Properties: `alarm requires acknowledge`, `alarm text`, `allocate memory for`, `cancel override`, `category`, `cov increment`, `critical`, `dead band`, `delay seconds`, `description`, `display name`, `each pulse`, `editing privilege`, `enable trend historian`, `enable trend log`, `expander`, `fault enabled`, `high limit`, `high limit enable`, `input number`, `input type`, `keep historical trends for`, `low limit`, `low limit enable`, `maximum value`, `minimum pres value`, `mode`, `network visible`, `object id is preset`, `object id number`, `override duration`, `potential alarm source`, `reference name`, `resolution`, `return enabled`, `return requires acknowledge`, `return text`, `sample every`, `show property page text`, `template`, `units`

#### Toggle

- Type: `fft`
- Properties: `editing privilege`, `property page text`, `reference name`, `show property page text`

#### Total Analog

- Type: `polltot`
- Properties: `communications enabled`, `default value`, `display name`, `display resolution`, `editing privilege`, `property page text`, `reference name`, `refresh time`, `show property page text`, `simulation value`, `valid`

#### True if < Constant

- Type: `ifltp`
- Properties: `editing privilege`, `hysteresis`, `property page text`, `reference name`, `show property page text`, `trip point`

#### True if < Variable

- Type: `iflt`
- Properties: `editing privilege`, `hysteresis`, `property page text`, `reference name`, `show property page text`

#### True if = Constant

- Type: `ifeqp`
- Properties: `editing privilege`, `property page text`, `reference name`, `show property page text`, `trip point`

#### True if = Variable

- Type: `ifeq`
- Properties: `editing privilege`, `property page text`, `reference name`, `show property page text`

#### True if > Constant

- Type: `ifgtp`
- Properties: `editing privilege`, `hysteresis`, `property page text`, `reference name`, `show property page text`, `trip point`

#### True if > Variable

- Type: `ifgt`
- Properties: `editing privilege`, `hysteresis`, `property page text`, `reference name`, `show property page text`

#### True if Color =

- Type: `tstclr`
- Properties: `cooling alarm`, `dark blue`, `editing privilege`, `free cool`, `gray`, `green`, `heating alarm`, `light blue`, `orange`, `property page text`, `reference name`, `show property page text`, `white`, `yellow`

#### Truncate

- Type: `trn`
- Properties: `reference name`

### U

#### U-Line Airflow Control

- Type: `flow`
- Properties: `active text`, `actual flow`, `alarm requires acknowledge`, `alarm text`, `auxiliary heat min airflow`, `category`, `cooling max airflow`, `critical`, `damper cycle count`, `damper cycle count allocate memory for`, `damper cycle count cov increment`, `damper cycle count description`, `damper cycle count enable trend historian`, `damper cycle count enable trend log`, `damper cycle count keep historical trends for`, `damper cycle count network visible`, `damper cycle count sample every`, `damper cycle object id is preset`, `damper cycle object id number`, `damper full close`, `damper full open`, `damper motor travel time`, `dead band`, `delay seconds`, `direction`, `display name`, `editing privilege`, `expander`, `fan control allocate memory for`, `fan control description`, `fan control display name`, `fan control enable trend historian`, `fan control enable trend log`, `fan control keep historical trends for`, `fan control network visible`, `fan control object id is preset`, `fan control object id number`, `fan control sample every`, `fault enabled`, `flow input cov increment`, `flow input description`, `flow input display name`, `flow input network visible`, `flow input object id is preset`, `flow input object id number`, `flow input trend allocate memory for`, `flow input trend enable trend historian`, `flow input trend enable trend log`, `flow input trend sample every`, `flow loop`, `flow measurement units`, `flow setpoint allocate memory for`, `flow setpoint cov increment`, `flow setpoint description`, `flow setpoint display name`, `flow setpoint enable trend historian`, `flow setpoint enable trend log`, `flow setpoint keep historical trends for`, `flow setpoint network visible`, `flow setpoint object id is preset`, `flow setpoint object id number`, `flow setpoint sample every`, `heating max airflow`, `high limit`, `high limit enable`, `inactive text`, `input resolution`, `keep historical trends for`, `low limit`, `low limit enable`, `minimum off time`, `minimum on time`, `occupied min airflow`, `output number`, `output type`, `polarity`, `potential alarm source`, `property page text`, `reference name`, `resolution`, `return enabled`, `return requires acknowledge`, `return text`, `show property page text`, `template`, `unoccupied min airflow`, `use supply air for heating when heat mode is on`

#### Up/Down Counter

- Type: `udcntr`
- Properties: `property page text`, `reference name`, `show property page text`

### V

#### Variable Duty Cycle

- Type: `duty`
- Properties: `editing privilege`, `period`, `property page text`, `reference name`, `show property page text`

#### Variable High Limit

- Type: `hilim`
- Properties: `reference name`

#### Variable High Signal Selector

- Type: `hisel`
- Properties: `reference name`

#### Variable Low Limit

- Type: `lolim`
- Properties: `reference name`

#### Variable Low Signal Selector

- Type: `losel`
- Properties: `reference name`

#### Version

- Type: `ver`
- Properties: `reference name`, `version`

### W

#### Wet Bulb Temperature Calculator

- Type: `wetb`
- Properties: `reference name`

### Z

#### Zone Controller

- Type: `zone`
- Properties: `cooling loop gain`, `editing privilege`, `heating loop gain`, `property page text`, `reference name`, `show property page text`

#### Zone Setpoint

- Type: `setpt`
- Properties: `color change hysteresis`, `cooling capacity`, `cooling design temperature`, `dark blue width`, `editing privilege`, `free cooling width`, `heating capacity`, `heating design temperature`, `light blue width`, `occupied cooling`, `occupied heating`, `orange width`, `property page text`, `reference name`, `show property page text`, `unoccupied cooling`, `unoccupied heating`, `yellow width`

#### Zone Setpoint - Plus

- Type: `setptf`
- Properties: `color change hysteresis`, `cooling capacity`, `cooling demand 1 width`, `cooling demand 2 width`, `cooling demand 3 width`, `cooling design temperature`, `dark blue width`, `editing privilege`, `free cooling width`, `heating capacity`, `heating demand 1 width`, `heating demand 2 width`, `heating demand 3 width`, `heating design temperature`, `light blue width`, `occupied cooling`, `occupied heating`, `orange width`, `property page text`, `reference name`, `show property page text`, `unoccupied cooling`, `unoccupied heating`, `yellow width`

#### Zone Setpoint - Plus with Learning Adaptive Optimal Start

- Type: `setp1f`
- Properties: `color change hysteresis`, `cooling alarm respond`, `cooling capacity`, `cooling demand 1 width`, `cooling demand 2 width`, `cooling demand 3 width`, `cooling design temperature`, `cooling trim`, `dark blue respond`, `dark blue width`, `editing privilege`, `free cooling width`, `heating alarm respond`, `heating capacity`, `heating demand 1 width`, `heating demand 2 width`, `heating demand 3 width`, `heating design temperature`, `heating trim`, `light blue respond`, `light blue width`, `occupied cooling`, `occupied heating`, `orange respond`, `orange width`, `property page text`, `reference name`, `show property page text`, `unoccupied cooling`, `unoccupied heating`, `yellow respond`, `yellow width`

#### Zone Setpoint With Demand

- Type: `setptd`
- Properties: `color change hysteresis`, `cooling capacity`, `cooling demand 1 width`, `cooling demand 2 width`, `cooling demand 3 width`, `cooling design temperature`, `dark blue width`, `editing privilege`, `free cooling width`, `heating capacity`, `heating demand 1 width`, `heating demand 2 width`, `heating demand 3 width`, `heating design temperature`, `light blue width`, `occupied cooling`, `occupied heating`, `orange width`, `property page text`, `reference name`, `show property page text`, `unoccupied cooling`, `unoccupied heating`, `yellow width`

#### Zone Setpoint With Demand and Learning Adaptive Optimal Start

- Type: `setp1d`
- Properties: `color change hysteresis`, `cooling alarm respond`, `cooling capacity`, `cooling demand 1 width`, `cooling demand 2 width`, `cooling demand 3 width`, `cooling design temperature`, `cooling trim`, `dark blue respond`, `dark blue width`, `editing privilege`, `free cooling width`, `heating alarm respond`, `heating capacity`, `heating demand 1 width`, `heating demand 2 width`, `heating demand 3 width`, `heating design temperature`, `heating trim`, `light blue respond`, `light blue width`, `occupied cooling`, `occupied heating`, `orange respond`, `orange width`, `property page text`, `reference name`, `show property page text`, `unoccupied cooling`, `unoccupied heating`, `yellow respond`, `yellow width`

#### Zone Setpoint with Learning Adaptive Optimal Start

- Type: `setp1`
- Properties: `color change hysteresis`, `cooling alarm respond`, `cooling capacity`, `cooling design temperature`, `cooling trim`, `dark blue respond`, `dark blue width`, `editing privilege`, `free cooling width`, `heating alarm respond`, `heating capacity`, `heating design temperature`, `heating trim`, `light blue respond`, `light blue width`, `occupied cooling`, `occupied heating`, `orange respond`, `orange width`, `property page text`, `reference name`, `show property page text`, `unoccupied cooling`, `unoccupied heating`, `yellow respond`, `yellow width`
