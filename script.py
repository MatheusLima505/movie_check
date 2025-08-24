import tkinter as tk
from tkinter import ttk
from pathlib import Path
import requests
import json
import matplotlib.pyplot as plt
import mplcursors

class MovieApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Movie API App")
        self.geometry("600x400")  # aumentei um pouco pra caber tudo
        self.create_widgets()

    def create_widgets(self):
        # Title label
        title_label = ttk.Label(self, text="Movie Search", font=("Arial", 16))
        title_label.pack(pady=10)

        create_list_button = ttk.Button(self, text="Create/Search List", command=self.create_list)
        create_list_button.pack(pady=5)

        import_online_button = ttk.Button(self, text="Import Online List", command=self.import_online)
        import_online_button.pack(pady=5)

        import_local_button = ttk.Button(self, text="Analyse List", command=self.select_list)
        import_local_button.pack(pady=5)

        # Chama a parte de pesquisa
        # self.create_list()
        # self.select_list()


    
    def import_online(self):
        list_window = tk.Toplevel(self)
        list_window.title("Import Online List")
        list_window.geometry("400x300")

        # Label e Entry para o token
        token_label = ttk.Label(list_window, text="Bearer Token:")
        token_label.pack(pady=5)
        token_entry = ttk.Entry(list_window, width=60)
        token_entry.pack(pady=5)

        def executar_api():
            bearer_token = token_entry.get()
            url = "https://api.themoviedb.org/3/account"
            headers = {
                "Authorization": f"Bearer {bearer_token}",
                "Content-Type": "application/json;charset=utf-8"
            }
            response = requests.get(url, headers=headers)
            data = response.json()
            if response.status_code == 200 and "id" in data:
                account_id = data["id"]
                # Buscar listas do usuário
                lists_url = f"https://api.themoviedb.org/3/account/{account_id}/lists"
                lists_resp = requests.get(lists_url, headers=headers)
                lists_data = lists_resp.json()
                # Limpa widgets antigos
                for widget in list_window.winfo_children():
                    widget.destroy()
                # Mostra seleção de listas
                ttk.Label(list_window, text="Selecione uma lista:").pack(pady=5)
                listas = lists_data.get("results", [])
                listbox = tk.Listbox(list_window, selectmode=tk.SINGLE, font=("Arial", 12), height=8)
                for lista in listas:
                    listbox.insert(tk.END, lista.get("name", "Sem nome"))
                listbox.pack(pady=5, fill=tk.X, padx=10)
                # Botão importar
                def importar_lista():
                    selected_index = listbox.curselection()
                    if selected_index:
                        selected_list = listas[selected_index[0]]
                        list_id = selected_list["id"]
                        print(f"Importando lista com ID: {list_id}")

                        # Buscar todos os itens da lista (paginado)
                        all_items = []
                        page = 1
                        while True:
                            items_url = f"https://api.themoviedb.org/3/list/{list_id}?page={page}"
                            items_resp = requests.get(items_url, headers=headers)
                            items_data = items_resp.json()
                            items = items_data.get("items", [])
                            all_items.extend(items)
                            if page >= items_data.get("total_pages", 1):
                                break
                            page += 1

                        # Salvar em arquivo
                        Path("./listas").mkdir(exist_ok=True)
                        file_path = Path(f"./listas/{selected_list['name']}.json")
                        # Salva todos os dados, mas substitui "items" pela lista completa
                        items_data["items"] = all_items
                        with open(file_path, "w", encoding="utf-8") as f:
                            json.dump(items_data, f, ensure_ascii=False, indent=2)
                        print(f"Lista salva em {file_path}")

                importar_btn = ttk.Button(list_window, text="Importar", command=importar_lista)
                importar_btn.pack(pady=10)
            else:
                ttk.Label(list_window, text="Token inválido ou erro de conexão.", foreground="red").pack(pady=5)

        executar_btn = ttk.Button(list_window, text="Executar", command=executar_api)
        executar_btn.pack(pady=10)

    def select_list(self):
        list_window = tk.Toplevel(self)
        list_window.title("Select Local List")
        list_window.geometry("1200x400")

        pasta = Path("./listas")
        file_names = [item.name for item in pasta.iterdir() if item.is_file()]

        self.file_listbox = tk.Listbox(list_window, selectmode=tk.SINGLE, font=("Arial", 14), height=8)
        for name in file_names:
            self.file_listbox.insert(tk.END, name)
        self.file_listbox.pack(pady=5, side=tk.LEFT, fill=tk.Y, padx=5)

        # Área para mostrar filmes e notas
        self.movies_text = tk.Text(list_window, width=50, height=20)
        self.movies_text.pack(pady=5, side=tk.LEFT, fill=tk.BOTH, expand=True)

        def mostrar_filmes(event):
            self.movies_text.delete(1.0, tk.END)
            selected = self.file_listbox.curselection()
            if selected:
                file_path = pasta / file_names[selected[0]]
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    items = data.get("items", [])
                    for item in items:
                        nome = item.get("title", "Sem nome")
                        nota = item.get("vote_average", "N/A")
                        self.movies_text.insert(tk.END, f"{nome} - Nota: {nota}\n")
                except Exception as e:
                    self.movies_text.insert(tk.END, f"Erro ao abrir o arquivo:\n{e}\nArquivo: {file_path}")

        self.file_listbox.bind("<<ListboxSelect>>", mostrar_filmes)

        def analisar_lista():
            selected = self.file_listbox.curselection()
            if selected:
                file_path = pasta / file_names[selected[0]]
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                items = data.get("items", [])
                api_key = "354663d73fda3ed40a615760c766a1fd"
                genres_map = self.get_genres_tmdb(api_key)

                # Contagem absoluta de gêneros
                genero_contagem = {}
                filmes_por_genero = {}
                for item in items:
                    for gid in item.get("genre_ids", []):
                        nome_genero = genres_map.get(gid, f"ID:{gid}")
                        genero_contagem[nome_genero] = genero_contagem.get(nome_genero, 0) + 1
                        filmes_por_genero.setdefault(nome_genero, []).append(item.get("title", "Sem nome"))

                generos = list(genero_contagem.keys())
                quantidades = [genero_contagem[g] for g in generos]
                self.movies_text.insert(tk.END, f"\n--- Quantidade de Filmes por Gênero ---\n")
                for g, q in zip(generos, quantidades):
                    self.movies_text.insert(tk.END, f"{g}: {q}\n")

                # Cria janela do gráfico com label para tooltip e área para filmes
                grafico_window = tk.Toplevel(self)
                grafico_window.title("Gráfico de Gêneros")
                grafico_window.geometry("700x800")

                tooltip_label = tk.Label(grafico_window, text="Passe o mouse sobre um gênero para ver detalhes.", font=("Arial", 12))
                tooltip_label.pack(pady=10)

                filmes_text = tk.Text(grafico_window, height=20, width=60)
                filmes_text.pack(pady=10)

                # Gráfico de pizza
                fig, ax = plt.subplots(figsize=(7, 7))
                wedges, texts = ax.pie(quantidades, labels=generos, startangle=90, autopct=None)
                plt.title("Distribuição de Filmes por Gênero")

                # Embed matplotlib figure in Tkinter window
                from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
                canvas = FigureCanvasTkAgg(fig, master=grafico_window)
                canvas.draw()
                canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

                # Tooltip e clique (já existente)
                cursor = mplcursors.cursor(wedges, hover=True)
                @cursor.connect("add")
                def on_add(sel):
                    genero = generos[sel.index]
                    quantidade = quantidades[sel.index]
                    tooltip_label.config(text=f"{genero}: {quantidade} filmes")

                def on_click(event):
                    if event.inaxes == ax:
                        for i, w in enumerate(wedges):
                            if w.contains_point((event.x, event.y)):
                                genero = generos[i]
                                filmes = filmes_por_genero.get(genero, [])
                                tooltip_label.config(text=f"Filmes do gênero {genero}: {len(filmes)} filmes")
                                filmes_text.delete(1.0, tk.END)
                                filmes_text.insert(tk.END, f"Filmes do gênero {genero}:\n\n")
                                for filme in filmes:
                                    filmes_text.insert(tk.END, f"- {filme}\n")
                                break

                fig.canvas.mpl_connect("button_press_event", on_click)

                # --- NOVO: Gráfico de ano de lançamento ---
                # Conta filmes por ano
                ano_contagem = {}
                for item in items:
                    ano = "???"
                    if "release_date" in item and item["release_date"]:
                        ano = item["release_date"][:4]
                    ano_contagem[ano] = ano_contagem.get(ano, 0) + 1

                anos = sorted(ano_contagem.keys())
                quantidades_ano = [ano_contagem[a] for a in anos]

                # Cria novo gráfico de barras
                fig_ano, ax_ano = plt.subplots(figsize=(7, 3))
                ax_ano.bar(anos, quantidades_ano, color="skyblue")
                ax_ano.set_xlabel("Ano de Lançamento")
                ax_ano.set_ylabel("Quantidade de Filmes")
                ax_ano.set_title("Quantidade de Filmes por Ano de Lançamento")
                plt.tight_layout()

                canvas_ano = FigureCanvasTkAgg(fig_ano, master=grafico_window)
                canvas_ano.draw()
                canvas_ano.get_tk_widget().pack(fill=tk.BOTH, expand=True, pady=10)

                # Contagem absoluta de notas (agrupando por nota arredondada)
                notas_contagem = {}
                for item in items:
                    nota = item.get("vote_average")
                    if nota is not None:
                        nota_rounded = round(nota)
                        notas_contagem[nota_rounded] = notas_contagem.get(nota_rounded, 0) + 1
                    else:
                        notas_contagem["???"] = notas_contagem.get("???", 0) + 1

                # Gráfico de notas (quantidade absoluta)
                notas_labels = list(notas_contagem.keys())
                notas_quantidades = [notas_contagem[n] for n in notas_labels]
                self.movies_text.insert(tk.END, f"\n--- Quantidade de Filmes por Nota ---\n")
                for n, q in zip(notas_labels, notas_quantidades):
                    self.movies_text.insert(tk.END, f"Nota {n}: {q}\n")
                plt.figure(figsize=(8,5))
                plt.bar([str(n) for n in notas_labels], notas_quantidades, color=plt.cm.Paired.colors[:len(notas_labels)])
                plt.xlabel("Nota")
                plt.ylabel("Quantidade de Filmes")
                plt.title("Quantidade de Filmes por Nota")
                plt.tight_layout()
                plt.show()

        analisar_btn = ttk.Button(list_window, text="Analisar", command=analisar_lista)
        analisar_btn.pack(pady=10, side=tk.BOTTOM)

    def create_list(self): 
        list_window = tk.Toplevel(self)
        list_window.title("Movie List")
        list_window.geometry("500x400")
        
        # Entry for movie name
        self.movie_entry = ttk.Entry(list_window, width=30)
        self.movie_entry.pack(pady=5)

        self.movie_entry.insert(0, "Enter movie name...")

        # Search button
        search_btn = ttk.Button(list_window, text="Search", command=self.search_movie)
        search_btn.pack(pady=5)

        # Results area
        self.result_text = tk.Text(list_window, height=10, width=40)
        self.result_text.pack(pady=10)

    def search_movie(self):
        movie_name = self.movie_entry.get()
        self.result_text.delete(1.0, tk.END)
        self.result_text.insert(tk.END, f"Searching for: {movie_name}\n(Result will appear here)")

    @staticmethod
    def get_genres_tmdb(api_key):
        url = f"https://api.themoviedb.org/3/genre/movie/list?api_key={api_key}&language=pt-BR"
        resp = requests.get(url)
        data = resp.json()
        return {g["id"]: g["name"] for g in data.get("genres", [])}


if __name__ == "__main__":
    app = MovieApp()
    app.mainloop()
