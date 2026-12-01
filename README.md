# Noite Eterna

**Noite Eterna** é um sistema de RPG criado por mim, Igor Félix da Silva, baseado na rolagem de dados D6 e ambientado em um mundo de escuridão completa. O principal objetivo do sistema é proporcionar liberdade aos jogadores, permitindo que criem seus personagens da maneira que desejarem e explorem diferentes possibilidades dentro desse universo sombrio.

Para facilitar a criação e o gerenciamento das fichas de personagem, além de auxiliar na organização das sessões, desenvolvi uma ficha online, disponível gratuitamente em:

**[Noite Eterna — Ficha Online](https://noite-eterna-ficha.vercel.app/)**

Entretanto, a versão online ainda não oferece a experiência completa que planejo para o sistema. Estou trabalhando em melhorias e novos recursos, incluindo uma versão local da ficha, que permitirá aos jogadores e mestres aproveitar todas as funcionalidades planejadas.

Além disso, também estou desenvolvendo a versão em PDF do livro de regras. Atualmente, o conteúdo está disponível apenas em formato de texto no meu Obsidian, e o objetivo é transformá-lo em um livro organizado e acessível, facilitando a consulta das regras durante as sessões.

## O que é a ficha local?

A **ficha local** foi desenvolvida para ampliar a experiência de jogar Noite Eterna, oferecendo ferramentas adicionais que tornam as sessões mais práticas, dinâmicas e imersivas.

Entre seus principais recursos, estão:

- **Controle de iniciativa:** acompanhe a ordem dos turnos diretamente pela ficha, facilitando o gerenciamento dos combates durante as sessões.
- **Bot de música integrado:** reproduza músicas para criar a atmosfera ideal para cada momento da aventura, aumentando a imersão dos jogadores.
- **Controle pelo mestre:** gerencie a reprodução das músicas diretamente pela ficha online, permitindo controlar a ambientação sonora de acordo com os acontecimentos da sessão.

A proposta é reunir ferramentas essenciais em um único ambiente, permitindo que o mestre se concentre na narrativa e que os jogadores mergulhem ainda mais fundo no universo de Noite Eterna.

## Como acessar a ficha local?

A versão local estará disponível para download diretamente pelo site hospedado na Vercel assim que sua integração estiver concluída.

**Por enquanto, já é possível tentar utilizar a versão local baixando os arquivos diretamente pelo GitHub!**

Em breve, a intenção é tornar esse processo mais simples e acessível, permitindo que qualquer pessoa consiga instalar e utilizar a ficha sem dificuldades.

O desenvolvimento de Noite Eterna continua em andamento, tanto na ficha quanto no livro de regras. A ideia é construir uma experiência cada vez mais completa para todos que desejam explorar esse mundo de escuridão.

## Aplicativo desktop

As releases versionadas incluem instaladores para Windows x64 e Linux amd64 (Debian, Ubuntu e derivados). Na sessão online, o mestre pode abrir **Baixar instaladores** para escolher o sistema e baixar a versão mais recente.

Baixe o `.exe` para instalar no Windows. No Linux, instale o `.deb` com duplo clique ou execute `sudo apt install ./Noite-Eterna-Linux-amd64.deb`, depois inicie **Noite Eterna** pelo menu de aplicativos. O pacote Linux depende de Python 3, Tkinter, Node.js e FFmpeg; na primeira execução, cria um ambiente Python isolado na pasta do usuário. O `cloudflared` deve ser instalado separadamente para usar o acesso online.

Para publicar os instaladores, crie e envie uma tag no formato `vMAJOR.MINOR.PATCH` (por exemplo, `v1.2.3`). O workflow `Build desktop releases` compila e anexa os dois arquivos à release do GitHub.

A release existente usa uma tag genérica e não contém instaladores; eles serão disponibilizados após a publicação da próxima release versionada.

O aplicativo verifica atualizações versionadas ao iniciar, pede confirmação antes de instalar e reinicia após uma atualização. No Linux, a instalação pede autorização do sistema. Configurações e bancos são preservados durante as atualizações.
