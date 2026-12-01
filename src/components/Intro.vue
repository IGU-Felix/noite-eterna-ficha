<template>
    <div class="intro-tela">

        <!-- FLORESTA (camadas de profundidade) -->
        <div class="intro-fundo"></div>

        <!-- GRÃO / RUÍDO -->
        <div class="intro-ruido"></div>

        <!-- VINHETA -->
        <div class="intro-vinheta"></div>

        <!-- CONTEÚDO -->
        <div class="intro-conteudo">
            <img class="intro-logo" src="/ne-logo-white.png" alt="Noite Eterna" />

            <Teleport to="body">
                <div class="intro-rodape">
                    <div class="intro-icones">
                        <button class="intro-icone" title="Mundo"> <!-- @click.stop="abrirMapa" -->
                            <img src="/buttons/map-btn.svg" alt="Mundo" />
                        </button>
                        <button class="intro-icone" title="Ameaças" @click.stop="abrirAmeaca">
                            <img src="/buttons/threat-bnt.svg" alt="Ameaças" />
                        </button>
                        <button class="intro-icone" title="Ficha" @click.stop="entrar">
                            <img src="/buttons/character-btn.svg" alt="Ficha" />
                        </button>
                        <button class="intro-icone" title="Anotações do mestre"
                            @click.stop="$emit('abrir-anotacoes')">
                            <img src="/buttons/book-btn.svg" alt="Livro" />
                        </button>
                        <button class="intro-icone" title="Sessão Online" @click.stop="abrirSessao">
                            <img src="/buttons/dm-bnt.svg" alt="Sessão Online" />
                        </button>
                        <button class="intro-icone intro-download" title="Baixar instaladores"
                            aria-label="Baixar instaladores" @click.stop="abrirInstaladores">
                            <svg viewBox="0 0 24 24" aria-hidden="true">
                                <path d="M12 3v12m0 0 5-5m-5 5-5-5M4 17v4h16v-4" />
                            </svg>
                        </button>
                    </div>
                </div>
            </Teleport>
        </div>

        <Teleport to="body">
            <div v-if="instaladoresAbertos" class="intro-instaladores-overlay" @click.self="instaladoresAbertos = false">
                <section class="intro-instaladores-dialog" role="dialog" aria-modal="true"
                    aria-labelledby="intro-instaladores-titulo">
                    <button class="intro-instaladores-fechar" title="Fechar" aria-label="Fechar"
                        @click="instaladoresAbertos = false">×</button>
                    <h2 id="intro-instaladores-titulo">Baixar Noite Eterna</h2>
                    <p v-if="instaladoresCarregando">Verificando instaladores disponíveis...</p>
                    <p v-else-if="instaladoresErro">{{ instaladoresErro }}</p>
                    <template v-else-if="instaladoresCarregados">
                        <a v-if="instaladorLinuxDisponivel" class="intro-instalador-link"
                            href="https://github.com/IGU-Felix/noite-eterna-ficha/releases/latest/download/Noite-Eterna-Linux-amd64.deb"
                            target="_blank" rel="noopener noreferrer">Linux (.deb)</a>
                        <a v-if="instaladorWindowsDisponivel" class="intro-instalador-link"
                            href="https://github.com/IGU-Felix/noite-eterna-ficha/releases/latest/download/Noite-Eterna-Windows-x64.exe"
                            target="_blank" rel="noopener noreferrer">Windows (.exe)</a>
                        <template v-if="!instaladorLinuxDisponivel && !instaladorWindowsDisponivel">
                            <p>Os instaladores ainda não foram publicados.</p>
                            <a class="intro-instaladores-release"
                                href="https://github.com/IGU-Felix/noite-eterna-ficha/releases/latest"
                                target="_blank" rel="noopener noreferrer">Ver releases no GitHub</a>
                        </template>
                    </template>
                </section>
            </div>
        </Teleport>

    </div>
</template>

<script setup>
import { ref, onMounted } from "vue"

const emit = defineEmits(["entrar", "abrir-ameaca", "consultar", "abrir-sessao", "abrir-mapa", "abrir-anotacoes"])
const mostrarDica = ref(false)
const instaladoresAbertos = ref(false)
const instaladoresCarregando = ref(false)
const instaladoresCarregados = ref(false)
const instaladoresErro = ref("")
const instaladorLinuxDisponivel = ref(false)
const instaladorWindowsDisponivel = ref(false)

function abrirMapa() {
  emit("abrir-mapa")
}

function entrar() {
    emit("entrar")
}

function abrirAmeaca() {
    emit("abrir-ameaca")
}

function abrirSessao() {
  emit("abrir-sessao")
}

async function abrirInstaladores() {
    instaladoresAbertos.value = true
    instaladoresCarregados.value = false
    instaladoresCarregando.value = true
    instaladoresErro.value = ""

    try {
        const response = await fetch(
            "https://api.github.com/repos/IGU-Felix/noite-eterna-ficha/releases/latest",
            { headers: { Accept: "application/vnd.github+json" } }
        )
        if (!response.ok) {
            throw new Error(`O GitHub respondeu com status ${response.status}.`)
        }

        const release = await response.json()
        const tagValida = /^v\d+\.\d+\.\d+$/.test(release.tag_name || "")
        const assets = Array.isArray(release.assets) ? release.assets : []
        const nomes = new Set(
            assets
                .filter(asset => asset && typeof asset.name === "string")
                .map(asset => asset.name)
        )
        instaladorLinuxDisponivel.value = tagValida && nomes.has("Noite-Eterna-Linux-amd64.deb")
        instaladorWindowsDisponivel.value = tagValida && nomes.has("Noite-Eterna-Windows-x64.exe")
        instaladoresCarregados.value = true
    } catch (erro) {
        const detalhe = erro instanceof Error ? erro.message : String(erro)
        instaladoresErro.value = `Não foi possível consultar os instaladores. ${detalhe}`
    } finally {
        instaladoresCarregando.value = false
    }
}

onMounted(() => {
    setTimeout(() => { mostrarDica.value = true }, 1400)
})
</script>

<style scoped>
.intro-tela {
    position: relative;
    width: 100%;
    height: 100vh;
    background: #0a0a0a;
    overflow: hidden;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: "Aubrey", system-ui;
}

/* ===== FLORESTA ===== */
.intro-fundo {
    position: absolute;
    inset: 0;
    background-image: url("/fundo_noite_eterna.svg");
    background-size: cover;
    background-position: center bottom;
    background-repeat: no-repeat;
    animation: zoomFundo 20s ease-in-out infinite alternate;
}

@keyframes zoomFundo {
    from {
        transform: scale(1);
    }

    to {
        transform: scale(1.06);
    }
}

/* ===== RUÍDO / GRÃO ===== */
.intro-ruido {
    position: absolute;
    inset: 0;
    pointer-events: none;
    opacity: 0.05;
    mix-blend-mode: overlay;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
    background-repeat: repeat;
}

/* ===== VINHETA ===== */
.intro-vinheta {
    position: absolute;
    inset: 0;
    pointer-events: none;

}

/* ===== CONTEÚDO ===== */
.intro-conteudo {
    position: relative;
    z-index: 2;
    display: flex;
    flex-direction: column;
    align-items: center;
    width: 100%;
    height: 100%;
    padding: 40px 20px;
}

.intro-logo {
    margin-top: 6vh;
    width: 680px;
    max-width: 70vw;
    height: auto;
    display: block;
    filter: drop-shadow(0 0 24px rgba(0, 0, 0, 0.6));
    animation: fade-in-top 2s ease-in-out;
}

@-webkit-keyframes fade-in-top {
    0% {
        -webkit-transform: translateY(-50px);
        transform: translateY(-50px);
        opacity: 0;
    }

    100% {
        -webkit-transform: translateY(0);
        transform: translateY(0);
        opacity: 1;
    }
}

@keyframes fade-in-top {
    0% {
        -webkit-transform: translateY(-50px);
        transform: translateY(-50px);
        opacity: 0;
    }

    100% {
        -webkit-transform: translateY(0);
        transform: translateY(0);
        opacity: 1;
    }
}

@keyframes respirarTitulo {

    0%,
    100% {
        color: #2a2a2a;
    }

    50% {
        color: #3a3a3a;
    }
}

.intro-dica {
    margin-top: 18px;
    font-size: 11px;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #666;
    opacity: 0;
    transition: opacity 1s ease;
}

.intro-dica.visivel {
    opacity: 1;
    animation: piscarDica 2.4s ease-in-out infinite;
}

@keyframes piscarDica {

    0%,
    100% {
        opacity: 0.35;
    }

    50% {
        opacity: 0.85;
    }
}

/* ===== RODAPÉ ===== */
.intro-rodape {
    position: fixed;
    left: 50%;
    bottom: 18px;
    z-index: 1000;
    transform: translateX(-50%);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 5px;
    pointer-events: auto;
}

.intro-marca {
    font-size: 12px;
    color: #a37bd9;
    letter-spacing: 0.5px;
}

.intro-icones {
    display: flex;
    gap: 8px;
}

.intro-icones {
    display: flex;
    gap: 6px;
}

.intro-icone {
    width: 40px;
    height: 40px;
    padding: 0;
    border: none;
    background: transparent;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: transform 0.2s ease, filter 0.2s ease;
    animation: fade-in-bottom 4s ease-in-out;
    filter: drop-shadow(0 0 5px rgba(255, 255, 254, 0.342));
}

.intro-icone img {
    width: 100%;
    height: 100%;
    display: block;
    filter: brightness(0.85);
    transition: filter 0.2s ease;
}

.intro-download svg {
    width: 23px;
    height: 23px;
    fill: none;
    stroke: #eee;
    stroke-width: 1.5;
    stroke-linecap: round;
    stroke-linejoin: round;
}

.intro-instaladores-overlay {
    position: fixed;
    inset: 0;
    z-index: 2000;
    display: grid;
    place-items: center;
    padding: 16px;
    background: rgba(0, 0, 0, 0.82);
    font-family: "Aubrey", system-ui;
}

.intro-instaladores-dialog {
    position: relative;
    width: min(100%, 320px);
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding: 24px;
    border: 1px solid #444;
    background: #111;
    color: #ddd;
    text-align: center;
}

.intro-instaladores-dialog h2 {
    margin: 0;
    color: #d9a441;
    font-size: 17px;
}

.intro-instaladores-dialog p {
    margin: 0;
    color: #aaa;
    font-size: 12px;
    line-height: 1.5;
}

.intro-instaladores-fechar {
    position: absolute;
    top: 6px;
    right: 8px;
    border: 0;
    background: transparent;
    color: #999;
    font: inherit;
    font-size: 20px;
    cursor: pointer;
}

.intro-instalador-link,
.intro-instaladores-release {
    padding: 9px 10px;
    border: 1px solid #d9a441;
    color: #d9a441;
    font-size: 13px;
    text-decoration: none;
}

.intro-instalador-link:hover,
.intro-instaladores-release:hover {
    background: #d9a441;
    color: #111;
}

.intro-icone:hover {
    transform: translateY(-3px);
    filter: drop-shadow(0 0 5px rgba(255, 255, 254, 0.712));
}


.intro-icone:hover img {
    filter: brightness(1.3) drop-shadow(0 0 8px rgba(22, 22, 22, 0.5));
}

@-webkit-keyframes fade-in-bottom {
    0% {
        -webkit-transform: translateY(50px);
        transform: translateY(50px);
        opacity: 0;
    }

    100% {
        -webkit-transform: translateY(0);
        transform: translateY(0);
        opacity: 1;
    }
}

@keyframes fade-in-bottom {
    0% {
        -webkit-transform: translateY(50px);
        transform: translateY(50px);
        opacity: 0;
    }

    100% {
        -webkit-transform: translateY(0);
        transform: translateY(0);
        opacity: 1;
    }
}
</style>