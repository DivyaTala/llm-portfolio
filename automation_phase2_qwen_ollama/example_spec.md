# Design Specification: 4-bit Up/Down Counter with Synchronous Reset

## Module Name
`counter_4bit`

## Ports
| Port      | Direction | Width | Description                            |
|-----------|-----------|-------|----------------------------------------|
| clk       | input     | 1     | Clock, rising-edge triggered           |
| rst_n     | input     | 1     | Active-low synchronous reset           |
| enable    | input     | 1     | Count enable                           |
| up_down   | input     | 1     | 1 = count up, 0 = count down           |
| load      | input     | 1     | Synchronous parallel load              |
| load_val  | input     | 4     | Value to load when load=1              |
| count     | output    | 4     | Current counter value                  |
| overflow  | output    | 1     | Asserted for one cycle on wrap-around  |

## Functional Description
- On every rising clock edge:
  - If rst_n = 0: count → 0, overflow → 0
  - Else if load = 1: count ← load_val
  - Else if enable = 1:
    - up_down = 1: count increments; overflow pulses when wrapping 15→0
    - up_down = 0: count decrements; overflow pulses when wrapping 0→15

## Reset
Synchronous, active-low (rst_n).

## Timing
- Clock period: 10 ns
- All inputs change on the negative clock edge (setup margin = 5 ns)
