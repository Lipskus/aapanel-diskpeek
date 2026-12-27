import {computed,ref} from 'vue'
import messages from './locales.json'

const tags = {en:'en',de:'de',fra:'fr',spa:'es',pt:'pt',vie:'vi',ind:'id',ru:'ru',kor:'ko',uk:'uk',it:'it',tur:'tr',zh:'zh-Hans',cht:'zh-Hant',fa:'fa',ar:'ar',lo:'lo'}
const language = ref<keyof typeof tags>('en')
export const locale = computed(()=>tags[language.value])
export const direction = computed(()=>['ar','fa'].includes(language.value)?'rtl':'ltr')
export function setLanguage(key:string){
 language.value = Object.prototype.hasOwnProperty.call(tags,key)?key as keyof typeof tags:'en'
}
export function tr(key:string){
 const dict=messages[language.value]
 return Object.prototype.hasOwnProperty.call(dict,key)?dict[key]:key
}
