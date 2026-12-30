<script setup lang="ts">
defineProps<{ title:string; subtitle:string; stationery?:boolean; plain?:boolean }>()
</script>
<template>
  <header v-if="plain" class="pc-title">
    <div style="flex:1 1 340px"><h1>{{ title }}</h1><p class="pc-sub">{{ subtitle }}</p></div>
    <slot/>
  </header>
  <header v-else class="pc-banner" :class="{store:stationery}">
    <div>
      <h1>{{ title }}</h1>
      <p>{{ subtitle }}</p>
      <div class="pc-line"><slot/></div>
    </div>
    <svg v-if="stationery" viewBox="0 0 390 180" aria-hidden="true">
      <ellipse cx="193" cy="159" rx="181" ry="10" fill="#002836" opacity=".28"/>
      <circle cx="191" cy="105" r="91" fill="#87dbbc" opacity=".2"/>
      <g transform="translate(218 29) rotate(12 42 65)">
        <rect width="92" height="121" rx="7" fill="#df8455"/><rect width="86" height="117" rx="6" fill="#ffad76"/>
        <rect x="20" y="20" width="50" height="35" rx="3" fill="#fff3d8"/>
        <path d="M29 32h30m-30 9h24" stroke="#cc7846" stroke-width="3"/>
        <path v-for="n in 9" :key="n" :d="'M-6 '+(n*11)+'h12'" stroke="#142f42" stroke-linecap="round" stroke-width="5"/>
      </g>
      <g transform="translate(73 40)">
        <path d="M0 65L-19 6 -18 -8 -10 3 11 65" fill="#ff9977"/>
        <path d="M6 62L0 -3 4 -19 10 -4 17 64" fill="#fed260"/>
        <path d="M0 -3l4 -16 6 15" fill="#fff1cf"/><path d="M3 -14l1 -5 2 5" fill="#233948"/>
        <path d="M20 69L28 1 38 2 31 70" fill="#8bb6fc"/>
        <g transform="rotate(18 39 59)"><rect x="35" y="-6" width="20" height="93" rx="2" fill="#ffcf61"/>
          <path v-for="n in 8" :key="n" :d="'M35 '+n*6+'h'+(n%2?6:11)" stroke="#9d551c" stroke-width="2"/></g>
        <path d="M-18 43H51L42 118H-9Z" fill="#43bdaa"/><path d="M32 43H51L42 118H25Z" fill="#148f84"/>
        <path d="M-2 62v32m9-32v32" stroke="#a3e6c6" stroke-width="4" stroke-linecap="round"/>
      </g>
      <g v-for="(color,i) in ['#8eaafb','#ffc456','#6ad7b4']" :key="color" :transform="'translate('+(120+i%2*12)+' '+(137-i*24)+')'">
        <path d="M155 0H12a12 12 0 0 0 0 24h143" :fill="color"/>
        <path d="M153 4H58a8 8 0 0 0 0 16h95Z" fill="#fff4d6"/>
        <path d="M13 0v24m6-24v24" stroke="#243949" opacity=".3" stroke-width="3"/>
        <path d="M72 10h79m-87 5h86" stroke="#e1d3b4"/>
        <path v-if="i===2" d="M113 11h12v29l-6 -5 -6 5Z" fill="#f16e55"/>
      </g>
      <path d="M294 160l28-70 30 70z M311 149h24l-13-28z" fill-rule="evenodd" fill="#f8cd60"/>
      <path d="M164 38l3 10 10 3-10 3-3 10-3-10-10-3 10-3ZM332 34l2 7 7 2-7 2-2 7-2-7-7-2 7-2Z" fill="#ffdb85"/>
    </svg>
    <svg v-else viewBox="0 0 490 190" aria-hidden="true">
      <circle cx="338" cy="87" r="64" fill="#ffcf77"/>
      <path d="M0 189Q80 81 209 141T490 66V190Z" fill="#49ab96"/>
      <path d="M80 190Q389 103 490 123V190Z" fill="#308477"/>
      <g fill="#fff4da" opacity=".8">
        <path d="M44 65q2-11 15-10a20 20 0 0 1 39-3q17-3 20 13Z"/>
        <path d="M362 69q4-10 13-8a15 15 0 0 1 30-3q18-2 19 11Z"/>
      </g>
      <path d="M134 37q7-1 11 5 4-6 12-5m-31 14q6-2 9 4 4-6 9-4" fill="none" stroke="#c4efdd" stroke-width="2"/>
      <g v-for="x in [106,258]" :key="x" :transform="'translate('+x+' 91)'">
        <path d="M0 0h124v89H0Z" fill="#ffcc81"/><path d="M-5 4l10-17h113l11 17Z" fill="#e87555"/>
        <path d="M-5 4h134v5H-5Z" fill="#a94538"/>
        <g v-for="n in 5" :key="n" :transform="'translate('+(n*22-15)+' 21)'">
          <path d="M0 0h13v19H0Z M0 32h13v19H0Z" fill="#205467" stroke="#fff4d8" stroke-width="3"/>
        </g>
      </g>
      <path d="M244 74V16" stroke="#fff6de" stroke-width="3"/><path d="M245 16q12-7 28-1v17q-13-6-28 0Z" fill="#ff9274"/>
      <path d="M187 86l57-37 57 37v97H187Z" fill="#ffedc5"/>
      <path d="M174 89l70-45 70 45h-17l-53-32-53 32Z" fill="#eb7653"/>
      <circle cx="244" cy="89" r="17" fill="#fffbeb" stroke="#205467" stroke-width="4"/>
      <path d="M244 79v10l8 3" stroke="#205467" stroke-linecap="round" fill="none" stroke-width="3"/>
      <path d="M220 179v-36a24 24 0 0 1 48 0v36Z" fill="#19475a"/>
      <path d="M244 119v61" stroke="#ffedc5" stroke-width="3"/>
      <path d="M203 116v53m82-53v53" stroke="#f6c182" stroke-width="9"/>
      <path d="M0 181h490v10H0" fill="#57bc95"/><path d="M197 179h94l16 11H181Z" fill="#fff0c7"/>
      <g v-for="(x,i) in [61,101,390,430]" :key="x" :transform="'translate('+x+' 183) scale('+(i%2?1:.75)+')'">
        <ellipse cy="-52" rx="26" ry="45" :fill="i%2?'#81d494':'#b3df8e'"/>
        <path d="M0 0v-72m0 39 13-19m-13 8-11-16" fill="none" stroke="#105658" stroke-width="4" stroke-linecap="round"/>
      </g>
      <path d="M0 190q9-33 35-18 19-28 43-3 37-23 64 5 27-15 39 16M314 190q16-30 46-19 24-33 51 1 34-26 47 5 24-23 32 13" fill="#16595c"/>
    </svg>
  </header>
</template>
<style scoped>
.pc-banner { position:relative; isolation:isolate; overflow:hidden; border-radius:20px; padding:29px 34px; display:flex; align-items:center; background:linear-gradient(110deg,#103e49,#13685f 65%,#389888); color:white; min-height:190px }
.store { background:linear-gradient(112deg,#113e49,#116b65 80%,#1e8175); min-height:174px }
.pc-banner h1 { color:#fff; font-size:clamp(26px,2.45vw,37px) }
.pc-banner p { margin:7px 0 20px; color:#d2eee9; line-height:1.55 }
.pc-banner>div { width:60% }
.pc-banner>svg { position:absolute; z-index:-1; bottom:0; right:0; height:auto; width:min(44%,515px) }
.store>svg { width:min(40%,405px); right:2% }
.pc-banner :deep(.pc-action) { background:#fff; color:#0b4f4a }
.pc-banner :deep(.pc-btn) { color:white; background:#ffffff12; border-color:#ffffff50 }
.pc-banner :deep(.pc-btn:hover) { color:white; background:#ffffff25 }
@media(max-width:720px) {
  .pc-banner { padding:22px; align-items:start }
  .pc-banner>div { width:100% }
  .pc-banner>svg { width:175px; right:0 }
  .pc-banner .pc-line { padding-right:138px }
}
@media(max-width:480px) {
  .pc-banner { padding:20px 16px 12px }
  .pc-banner p { margin:8px 0 12px; font-size:13px }
  .pc-banner .pc-line { padding-right:0; padding-bottom:67px }
  .pc-banner>svg { width:184px }
  .pc-banner.store>svg { width:164px }
}
</style>
