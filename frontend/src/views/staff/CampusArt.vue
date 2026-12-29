<script setup lang="ts">
defineProps<{ hostel: boolean }>()
</script>

<template>
  <svg viewBox="0 0 490 220" fill="none" aria-hidden="true" focusable="false">
    <circle cx="326" cy="158" r="152" fill="white" fill-opacity=".06"/>
    <circle cx="326" cy="158" r="125" stroke="white" stroke-opacity=".17" stroke-dasharray="4 6"/>
    <circle cx="326" cy="158" r="102" fill="#ffe0a3" :fill-opacity="hostel ? 1 : .17"/>
    <g v-if="hostel">
      <path d="M18 218Q114 111 262 181Q362 103 490 147V220H12Z" fill="#46a997"/>
      <path d="M109 69q0-10 13-10c4-18 32-20 39 2q17-4 17 8zM355 91q0-14 17-13c9-28 43-19 45 2q13-1 14 11Z" fill="#d9fcf7" opacity=".72"/>
      <path d="M200 42q7-1 10 6 2-7 11-6m-44-9q6 0 8 5 2-5 8-5" stroke="#a1e4d8" stroke-width="2"/>
      <path d="M129 119h236v97H129z" fill="#f7d5ad"/>
      <path d="M119 125l14-22h219l19 22z" fill="#e47852"/>
      <path d="M124 125h242" stroke="#b75743" stroke-width="5"/>
      <path d="M205 93l57-38 56 38v120H205z" fill="#fff1d6"/>
      <path d="M207 105l55-36 54 36V94l-54-37-55 37z" fill="#efba94"/>
      <path d="M196 97l66-44 66 44" stroke="#e4734c" stroke-linejoin="round" stroke-width="10"/>
      <path d="M261 50V14" stroke="#fff1d6" stroke-width="3"/>
      <path d="M263 14l31 9-31 10" fill="#ff9464"/>
      <circle cx="262" cy="99" r="16" fill="#fff" stroke="#eaa976" stroke-width="4"/>
      <path d="M262 89v10l7 4" stroke="#22545a" stroke-linecap="round" stroke-width="2.5"/>
      <g v-for="x in [142,174,217,288,329,360]" :key="x">
        <g v-for="y in [136,172]" :key="y" :transform="'translate('+x+' '+y+')'">
          <rect width="18" height="24" fill="#286273" stroke="#fff5d9" stroke-width="3"/>
          <path d="M0 9h18M9 0v24" stroke="#adced0" stroke-width="1.6"/>
          <path d="M-4 26h26" stroke="#dd9365" stroke-width="3"/>
        </g>
      </g>
      <path d="M242 212v-50a20 20 0 0 1 40 0v50" fill="#224354" stroke="#f6c08e" stroke-width="5"/>
      <path d="M262 163v44m-19-44h38" stroke="#a3cdd3" stroke-width="2"/>
      <path d="M232 207h60v5h-60zm-8 7h76v6h-76z" fill="#ffc592"/>
      <g v-for="(x,i) in [77,114,390,438]" :key="x" :transform="'translate('+x+' '+(i%2?12:40)+')'">
        <path d="M0 44C-11 44-45 146 0 146S10 44 0 44" :fill="i%2?'#86c998':'#38aa90'"/>
        <path d="M0 192V80m0 40-14-14m14 32 15-18" stroke="#176c63" stroke-width="3"/>
      </g>
      <path d="M0 220Q35 178 64 196Q89 152 127 193Q160 167 182 202Q204 191 221 220M304 220Q324 177 359 201Q386 165 410 194Q449 145 490 192V220" fill="#145451"/>
      <path d="M61 220q5-30 49-10 44-33 62 10m175 0q16-28 47-10 10-30 53-12l34 22" fill="#289982"/>
    </g>
    <g v-else>
      <path d="M104 220V48q0-10 10-10h313q10 0 10 10v172" stroke="#c7bdfd" stroke-width="7"/>
      <path d="M86 38h371" stroke="#ffcb88" stroke-width="6" stroke-linecap="round"/>
      <g v-for="(x,i) in [309,200]" :key="x" :transform="'translate('+x+' 0)'">
        <path d="M-9 39q-1-16 12-13 15 6 0 20L0 56l-56 32h112L0 56" stroke="#ffc486" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M-23 65l-45 19-24 63 40 15 9-22v80h86v-80l9 22 40-15-24-63-45-19-23 9z" :fill="i?'#fff6e4':'#77b8f5'"/>
        <path d="M-43 140v-29l-16 49 7 2zm86 0v-29l16 49-7 2z" fill="#46438b" opacity=".2"/>
        <path d="M-24 65l6-8h36l6 8-24 43Z" fill="#dee9f9"/>
        <path d="M-19 57L0 77l19-20" fill="#7a91c6"/>
        <path d="M-10 73h20l-6 12 9 74-13 15-13-15 9-74z" fill="#263c75"/>
        <path d="M-9 123l16-14m-17 32 19-16m-20 33 22-17" stroke="#efaf62" stroke-width="5"/>
        <path d="M-18 57L0 74l-17 18-10-26zm36 0L0 74l17 18 10-26z" :fill="i?'white':'#b2dbff'"/>
        <path d="M-89 140l38 15m102 0 38-15" stroke="#394c87" stroke-width="4"/>
        <path d="M19 111h18v15l-9 6-9-6z" fill="#314878"/>
        <path d="M24 118l4 4 4-4" stroke="#ffd492" stroke-width="2"/>
      </g>
      <g v-for="(color,i) in ['#f69f67','#fcd69d','#78c4bc']" :key="color" :transform="'translate('+(340+i*5)+' '+(202-i*19)+')'">
        <rect width="119" height="20" rx="9" :fill="color"/>
        <path d="M11 12h100" stroke="#542457" stroke-opacity=".2" stroke-width="3" stroke-linecap="round"/>
      </g>
      <path d="M64 190q-49-13-41-57 44 8 41 57m0 0q-9-75 17-80 12 29-17 80m1 0q16-41 48-34-1 29-48 34" fill="#7ad1b1"/>
      <path d="M38 185h55l-7 35H46z" fill="#ffc184"/>
    </g>
  </svg>
</template>
