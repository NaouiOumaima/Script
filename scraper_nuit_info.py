import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import json
import os
from typing import Dict, List
import time
import re

class NuitInfoScraper:
    """
    Scraper complet pour extraire TOUTES les données du site Nuit de l'Info
    - Textes
    - Liens (internes/externes)
    - Images (URLs + téléchargement)
    - PDFs (URLs + téléchargement)
    - Vidéos
    - Boutons
    - Formulaires
    """
    
    def __init__(self, base_url='https://www.nuitdelinfo.com'):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        # Créer dossiers de sortie
        os.makedirs('data/nuit_info', exist_ok=True)
        os.makedirs('data/nuit_info/images', exist_ok=True)
        os.makedirs('data/nuit_info/pdfs', exist_ok=True)
        
        # Stockage des données
        self.all_data = {
            'texts': [],
            'links': [],
            'images': [],
            'pdfs': [],
            'videos': [],
            'buttons': [],
            'forms': [],
            'pages_scraped': []
        }
    
    def scrape_complete_site(self):
        """Scraper le site complet"""
        print("="*70)
        print("🚀 EXTRACTION COMPLÈTE - NUIT DE L'INFO")
        print("="*70)
        
        # Pages principales à scraper
        pages_to_scrape = [
            '/',
            '/inscription/defis/liste',
            '/inscription/organisateur',
            '/inscription/partenaire',
            '/faq',
            '/archives'
        ]
        
        for page in pages_to_scrape:
            url = urljoin(self.base_url, page)
            print(f"\n📄 Scraping: {url}")
            self.scrape_single_page(url)
            time.sleep(1)  # Respecter le serveur
        
        # Sauvegarder résultats
        self.save_all_data()
        self.generate_report()
        
        print("\n" + "="*70)
        print("✅ EXTRACTION TERMINÉE")
        print("="*70)
    
    def scrape_single_page(self, url: str):
        """Scraper une page spécifique"""
        try:
            response = self.session.get(url, timeout=15)
            response.encoding = 'utf-8'
            
            if response.status_code != 200:
                print(f"❌ Erreur {response.status_code}")
                return
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # 1. Extraire TOUS les textes
            self.extract_texts(soup, url)
            
            # 2. Extraire TOUS les liens
            self.extract_links(soup, url)
            
            # 3. Extraire TOUTES les images
            self.extract_images(soup, url)
            
            # 4. Extraire TOUS les PDFs
            self.extract_pdfs(soup, url)
            
            # 5. Extraire TOUTES les vidéos
            self.extract_videos(soup, url)
            
            # 6. Extraire TOUS les boutons
            self.extract_buttons(soup, url)
            
            # 7. Extraire TOUS les formulaires
            self.extract_forms(soup, url)
            
            self.all_data['pages_scraped'].append(url)
            
            print(f"✅ Page extraite: {url}")
            
        except Exception as e:
            print(f"❌ Erreur: {e}")
    
    def extract_texts(self, soup: BeautifulSoup, source_url: str):
        """Extraire TOUS les textes de la page"""
        print("  📝 Extraction textes...")
        
        # Titres
        for tag in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            for elem in soup.find_all(tag):
                text = elem.get_text(strip=True)
                if text and len(text) > 3:
                    self.all_data['texts'].append({
                        'type': f'heading_{tag}',
                        'text': text,
                        'source_url': source_url
                    })
        
        # Paragraphes
        for p in soup.find_all('p'):
            text = p.get_text(strip=True)
            if text and len(text) > 10:
                self.all_data['texts'].append({
                    'type': 'paragraph',
                    'text': text,
                    'source_url': source_url
                })
        
        # Listes
        for ul in soup.find_all(['ul', 'ol']):
            items = [li.get_text(strip=True) for li in ul.find_all('li')]
            if items:
                self.all_data['texts'].append({
                    'type': 'list',
                    'items': items,
                    'source_url': source_url
                })
        
        # Divs avec contenu textuel important
        for div in soup.find_all('div', class_=re.compile(r'content|text|description')):
            text = div.get_text(strip=True)
            if text and len(text) > 50:
                self.all_data['texts'].append({
                    'type': 'content_div',
                    'text': text[:500],  # Limiter longueur
                    'source_url': source_url
                })
        
        print(f"    ✓ {len([t for t in self.all_data['texts'] if t['source_url'] == source_url])} textes extraits")
    
    def extract_links(self, soup: BeautifulSoup, source_url: str):
        """Extraire TOUS les liens"""
        print("  🔗 Extraction liens...")
        
        for a in soup.find_all('a', href=True):
            href = a['href']
            full_url = urljoin(self.base_url, href)
            
            # Catégoriser le lien
            link_type = 'internal' if self.base_url in full_url else 'external'
            
            link_data = {
                'url': full_url,
                'text': a.get_text(strip=True),
                'title': a.get('title', ''),
                'type': link_type,
                'source_url': source_url,
                'classes': a.get('class', [])
            }
            
            # Détecter type spécifique
            if href.endswith('.pdf'):
                link_data['content_type'] = 'pdf'
            elif 'video' in href or 'youtube' in href or 'vimeo' in href:
                link_data['content_type'] = 'video'
            elif any(word in href for word in ['inscription', 'register', 'signup']):
                link_data['content_type'] = 'registration'
            elif any(word in href for word in ['defi', 'challenge']):
                link_data['content_type'] = 'challenge'
            
            self.all_data['links'].append(link_data)
        
        print(f"    ✓ {len([l for l in self.all_data['links'] if l['source_url'] == source_url])} liens extraits")
    
    def extract_images(self, soup: BeautifulSoup, source_url: str):
        """Extraire TOUTES les images"""
        print("  🖼️  Extraction images...")
        
        for img in soup.find_all('img'):
            src = img.get('src', '')
            if not src:
                continue
            
            full_url = urljoin(self.base_url, src)
            
            image_data = {
                'url': full_url,
                'alt': img.get('alt', ''),
                'title': img.get('title', ''),
                'width': img.get('width', ''),
                'height': img.get('height', ''),
                'source_url': source_url
            }
            
            # Télécharger l'image
            filename = self.download_image(full_url)
            if filename:
                image_data['local_path'] = filename
            
            self.all_data['images'].append(image_data)
        
        # Chercher images dans CSS background
        for elem in soup.find_all(style=re.compile(r'background.*url')):
            style = elem.get('style', '')
            urls = re.findall(r'url\(["\']?([^"\']+)["\']?\)', style)
            for url in urls:
                full_url = urljoin(self.base_url, url)
                self.all_data['images'].append({
                    'url': full_url,
                    'type': 'background',
                    'source_url': source_url
                })
        
        print(f"    ✓ {len([i for i in self.all_data['images'] if i['source_url'] == source_url])} images extraites")
    
    def extract_pdfs(self, soup: BeautifulSoup, source_url: str):
        """Extraire TOUS les PDFs"""
        print("  📄 Extraction PDFs...")
        
        # PDFs dans liens
        for a in soup.find_all('a', href=re.compile(r'\.pdf$', re.I)):
            href = a['href']
            full_url = urljoin(self.base_url, href)
            
            pdf_data = {
                'url': full_url,
                'title': a.get_text(strip=True),
                'description': a.get('title', ''),
                'source_url': source_url
            }
            
            # Télécharger le PDF
            filename = self.download_pdf(full_url)
            if filename:
                pdf_data['local_path'] = filename
            
            self.all_data['pdfs'].append(pdf_data)
        
        # PDFs dans iframes
        for iframe in soup.find_all('iframe', src=re.compile(r'\.pdf$', re.I)):
            src = iframe['src']
            full_url = urljoin(self.base_url, src)
            
            self.all_data['pdfs'].append({
                'url': full_url,
                'type': 'embedded',
                'source_url': source_url
            })
        
        print(f"    ✓ {len([p for p in self.all_data['pdfs'] if p['source_url'] == source_url])} PDFs extraits")
    
    def extract_videos(self, soup: BeautifulSoup, source_url: str):
        """Extraire TOUTES les vidéos"""
        print("  🎥 Extraction vidéos...")
        
        # Vidéos YouTube/Vimeo dans iframes
        for iframe in soup.find_all('iframe'):
            src = iframe.get('src', '')
            if 'youtube' in src or 'vimeo' in src or 'dailymotion' in src:
                self.all_data['videos'].append({
                    'url': src,
                    'platform': 'youtube' if 'youtube' in src else 'vimeo' if 'vimeo' in src else 'other',
                    'title': iframe.get('title', ''),
                    'source_url': source_url
                })
        
        # Vidéos HTML5
        for video in soup.find_all('video'):
            sources = [s.get('src', '') for s in video.find_all('source')]
            self.all_data['videos'].append({
                'sources': sources,
                'type': 'html5',
                'poster': video.get('poster', ''),
                'source_url': source_url
            })
        
        # Liens vers vidéos
        for a in soup.find_all('a', href=re.compile(r'youtube|vimeo|video', re.I)):
            href = a['href']
            self.all_data['videos'].append({
                'url': href,
                'text': a.get_text(strip=True),
                'type': 'link',
                'source_url': source_url
            })
        
        print(f"    ✓ {len([v for v in self.all_data['videos'] if v['source_url'] == source_url])} vidéos extraites")
    
    def extract_buttons(self, soup: BeautifulSoup, source_url: str):
        """Extraire TOUS les boutons"""
        print("  🔘 Extraction boutons...")
        
        # Boutons <button>
        for button in soup.find_all('button'):
            self.all_data['buttons'].append({
                'type': 'button',
                'text': button.get_text(strip=True),
                'classes': button.get('class', []),
                'id': button.get('id', ''),
                'onclick': button.get('onclick', ''),
                'source_url': source_url
            })
        
        # Inputs type submit/button
        for inp in soup.find_all('input', type=re.compile(r'submit|button', re.I)):
            self.all_data['buttons'].append({
                'type': 'input_button',
                'value': inp.get('value', ''),
                'name': inp.get('name', ''),
                'classes': inp.get('class', []),
                'source_url': source_url
            })
        
        # Liens stylisés en boutons
        for a in soup.find_all('a', class_=re.compile(r'btn|button', re.I)):
            self.all_data['buttons'].append({
                'type': 'link_button',
                'text': a.get_text(strip=True),
                'href': a.get('href', ''),
                'classes': a.get('class', []),
                'source_url': source_url
            })
        
        print(f"    ✓ {len([b for b in self.all_data['buttons'] if b['source_url'] == source_url])} boutons extraits")
    
    def extract_forms(self, soup: BeautifulSoup, source_url: str):
        """Extraire TOUS les formulaires"""
        print("  📋 Extraction formulaires...")
        
        for form in soup.find_all('form'):
            fields = []
            
            # Extraire tous les champs
            for inp in form.find_all(['input', 'textarea', 'select']):
                field = {
                    'type': inp.name,
                    'input_type': inp.get('type', ''),
                    'name': inp.get('name', ''),
                    'id': inp.get('id', ''),
                    'placeholder': inp.get('placeholder', ''),
                    'required': inp.has_attr('required')
                }
                fields.append(field)
            
            self.all_data['forms'].append({
                'action': form.get('action', ''),
                'method': form.get('method', 'GET'),
                'id': form.get('id', ''),
                'classes': form.get('class', []),
                'fields': fields,
                'source_url': source_url
            })
        
        print(f"    ✓ {len([f for f in self.all_data['forms'] if f['source_url'] == source_url])} formulaires extraits")
    
    def download_image(self, url: str) -> str:
        """Télécharger une image"""
        try:
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                # Générer nom de fichier
                filename = os.path.basename(urlparse(url).path)
                if not filename:
                    filename = f"image_{hash(url)}.jpg"
                
                filepath = f"data/nuit_info/images/{filename}"
                
                with open(filepath, 'wb') as f:
                    f.write(response.content)
                
                return filepath
        except:
            return None
    
    def download_pdf(self, url: str) -> str:
        """Télécharger un PDF"""
        try:
            response = self.session.get(url, timeout=30)
            if response.status_code == 200:
                filename = os.path.basename(urlparse(url).path)
                if not filename.endswith('.pdf'):
                    filename = f"document_{hash(url)}.pdf"
                
                filepath = f"data/nuit_info/pdfs/{filename}"
                
                with open(filepath, 'wb') as f:
                    f.write(response.content)
                
                return filepath
        except:
            return None
    
    def save_all_data(self):
        """Sauvegarder toutes les données"""
        print("\n💾 Sauvegarde des données...")
        
        # JSON complet
        with open('data/nuit_info/complete_data.json', 'w', encoding='utf-8') as f:
            json.dump(self.all_data, f, ensure_ascii=False, indent=2)
        
        # Fichiers séparés par type
        for data_type in ['texts', 'links', 'images', 'pdfs', 'videos', 'buttons', 'forms']:
            filename = f'data/nuit_info/{data_type}.json'
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.all_data[data_type], f, ensure_ascii=False, indent=2)
            print(f"  ✓ {filename}")
    
    def generate_report(self):
        """Générer rapport d'extraction"""
        print("\n📊 RAPPORT D'EXTRACTION")
        print("-" * 70)
        print(f"  Pages scrapées:      {len(self.all_data['pages_scraped'])}")
        print(f"  Textes extraits:     {len(self.all_data['texts'])}")
        print(f"  Liens trouvés:       {len(self.all_data['links'])}")
        print(f"  Images extraites:    {len(self.all_data['images'])}")
        print(f"  PDFs trouvés:        {len(self.all_data['pdfs'])}")
        print(f"  Vidéos trouvées:     {len(self.all_data['videos'])}")
        print(f"  Boutons extraits:    {len(self.all_data['buttons'])}")
        print(f"  Formulaires trouvés: {len(self.all_data['forms'])}")
        print("-" * 70)
        
        # Sauvegarder rapport
        report = f"""
RAPPORT D'EXTRACTION - NUIT DE L'INFO
Date: {time.strftime('%Y-%m-%d %H:%M:%S')}

STATISTIQUES:
- Pages scrapées: {len(self.all_data['pages_scraped'])}
- Textes extraits: {len(self.all_data['texts'])}
- Liens trouvés: {len(self.all_data['links'])}
- Images extraites: {len(self.all_data['images'])}
- PDFs trouvés: {len(self.all_data['pdfs'])}
- Vidéos trouvées: {len(self.all_data['videos'])}
- Boutons extraits: {len(self.all_data['buttons'])}
- Formulaires trouvés: {len(self.all_data['forms'])}

FICHIERS GÉNÉRÉS:
- data/nuit_info/complete_data.json (données complètes)
- data/nuit_info/texts.json
- data/nuit_info/links.json
- data/nuit_info/images.json (+ images téléchargées dans /images/)
- data/nuit_info/pdfs.json (+ PDFs téléchargés dans /pdfs/)
- data/nuit_info/videos.json
- data/nuit_info/buttons.json
- data/nuit_info/forms.json
        """
        
        with open('data/nuit_info/REPORT.txt', 'w', encoding='utf-8') as f:
            f.write(report)


# EXÉCUTION
if __name__ == "__main__":
    scraper = NuitInfoScraper()
    scraper.scrape_complete_site()
    
    print("\n🎉 Extraction terminée!")
    print("📁 Vérifiez le dossier: data/nuit_info/")
